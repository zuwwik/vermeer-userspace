#!/usr/bin/env python3
"""Configure the pinned Android 13 images and Vermeer bridges on a running host."""
import argparse
import configparser
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET


def run(command, **kwargs):
    return subprocess.run([str(value) for value in command], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--share', type=Path, default=Path('/usr/local/share/vermeer-waydroid'))
    parser.add_argument('--uid', type=int, default=1000)
    parser.add_argument('--display', default='wayland-0')
    parser.add_argument('--initialize', action='store_true', help='Initialize Waydroid if no configuration exists')
    args = parser.parse_args()
    if os.geteuid() or not 1000 <= args.uid < 65534:
        parser.error('Run as root and specify the desktop user UID')
    if not re.fullmatch(r'wayland-\d+', args.display):
        parser.error('Expected a Wayland socket name such as wayland-0')
    share = args.share.resolve(strict=True)
    source = share / 'waydroid'
    lock = json.loads((share / 'images.lock').read_text())
    if lock['arch'] != 'arm64_only' or lock['android_api'] != 33:
        raise ValueError('This integration targets Android 13 ARM64-only')
    images = Path('/etc/waydroid-extra/images')
    for name, item in lock['images'].items():
        with (images / (name + '.img')).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != item['image_sha256']:
                raise ValueError('Installed Android image does not match the lock: ' + name)
    spec = importlib.util.spec_from_file_location('codec2_installer', source / 'install-codec2.py')
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    gralloc = share / 'libminigbm_gralloc_gbm_mesa.so'
    hashes = dict((name.strip(), digest) for digest, name in
                  (line.split(None, 1) for line in (source / 'SHA256SUMS').read_text().splitlines()))
    data = gralloc.read_bytes()
    if hashlib.sha256(data).hexdigest() != hashes['waydroid/prebuilt/android13-arm64/libminigbm_gralloc_gbm_mesa.so']:
        raise ValueError('Gralloc checksum mismatch')
    installer.check_elf(gralloc, data)
    config_path = Path('/var/lib/waydroid/waydroid.cfg')
    if not config_path.exists():
        if not args.initialize:
            parser.error('Initialize Waydroid first or use --initialize')
        run(['waydroid', 'init', '-s', 'VANILLA'])
    state = subprocess.check_output(['lxc-info', '-P', '/var/lib/waydroid/lxc',
                                     '-n', 'waydroid', '-sH'], text=True).strip()
    if state != 'STOPPED':
        parser.error('Stop the Waydroid session and container before configuration')
    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = str
    config.read(config_path)
    if config.get('waydroid', 'arch') != lock['arch'] or config.get('waydroid', 'vendor_type') != 'MAINLINE':
        raise ValueError('Waydroid architecture or vendor type differs from the matched images')
    if Path(config.get('waydroid', 'images_path')).resolve() != images:
        raise ValueError('Waydroid uses a different images directory')
    if config.get('waydroid', 'hwbinder') != 'hwbinder':
        raise ValueError('The sensor service requires the matching /dev/hwbinder device')
    backup = Path('/var/backups') / ('vermeer-waydroid-' + str(time.time_ns()))
    backup.mkdir(mode=0o700)
    records = []

    def put(path, content, mode=0o644):
        path = Path(path)
        if path.is_symlink():
            raise ValueError('Refusing to replace a symlink: ' + str(path))
        record = {'path': str(path), 'existed': path.exists()}
        if path.exists():
            record.update(copy=str(len(records)), mode=stat.S_IMODE(path.stat().st_mode))
            installer.atomic_write(backup / record['copy'], path.read_bytes(), 0o600)
        records.append(record)
        installer.atomic_write(backup / 'restore.json',
                               (json.dumps(records, indent=2) + '\n').encode(), 0o600)
        installer.atomic_write(path, content, mode)

    overlay = Path('/var/lib/waydroid/overlay')
    with tempfile.TemporaryDirectory(prefix='vermeer-waydroid-', dir='/run') as temporary:
        vendor = Path(temporary)
        run(['mount', '-o', 'loop,ro', images / 'vendor.img', vendor])
        try:
            manifest = ET.fromstring((vendor / 'etc/vintf/manifest.xml').read_text())
            for hal in list(manifest):
                if hal.tag == 'hal' and hal.findtext('name') == 'android.hardware.media.omx':
                    manifest.remove(hal)
            ET.indent(manifest)
            manifest_data = ET.tostring(manifest) + b'\n'
            policy = (vendor / 'etc/seccomp_policy/mediaswcodec.policy').read_text()
        finally:
            run(['umount', vendor])
    run(['python3', source / 'install-codec2.py', '--include-camera'])
    # The Codec2 installer rewrites its properties; retain them in the next edit.
    config.read(config_path)
    if not any(line.strip().startswith('sched_setscheduler:') for line in policy.splitlines()):
        policy = policy.rstrip() + '\nsched_setscheduler: 1\n'
    put(overlay / 'vendor/etc/vintf/manifest.xml', manifest_data)
    put(overlay / 'vendor/etc/seccomp_policy/mediaswcodec.policy', policy.encode())
    put(overlay / 'vendor/etc/task_profiles.json', (json.dumps({'Profiles': [{
        'Name': 'MaxPerformance', 'Actions': [{'Name': 'SetTimerSlack',
        'Params': {'Slack': '50000'}}]}]}, indent=2) + '\n').encode())
    put(overlay / 'vendor/lib64/libminigbm_gralloc_gbm_mesa.so', data)
    put(overlay / 'system/etc/init/vermeer-minigbm.rc', (share / 'vermeer-minigbm.rc').read_bytes())
    put('/etc/systemd/system/vermeer-waydroid-sensors.service.d/session.conf',
        ('[Service]\nEnvironment=VERMEER_WAYLAND_SOCKET=/run/user/' +
         str(args.uid) + '/' + args.display + '\n').encode())
    config.set('properties', 'waydroid.stub_sensors_hal', '0')
    for name, item in lock['images'].items():
        config.set('waydroid', name + '_datetime', str(item['datetime']))
    output = io.StringIO()
    config.write(output)
    put(config_path, output.getvalue().encode())
    base = Path('/var/lib/waydroid/waydroid_base.prop')
    lines = [line for line in base.read_text().splitlines()
             if not line.startswith('waydroid.stub_sensors_hal=')]
    put(base, ('\n'.join(lines) + '\nwaydroid.stub_sensors_hal=0\n').encode())
    run(['systemctl', 'daemon-reload'])
    receipt = {'images': lock, 'uid': args.uid, 'wayland_display': args.display,
               'backup': str(backup)}
    installer.atomic_write(Path('/var/lib/vermeer-waydroid/configured.json'),
                           (json.dumps(receipt, indent=2) + '\n').encode(), 0o600)
    os.sync()
    print('Configured Vermeer Waydroid. Backup:', backup)


if __name__ == '__main__':
    main()
