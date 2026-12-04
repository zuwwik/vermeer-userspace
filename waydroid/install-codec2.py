#!/usr/bin/env python3
"""Install the Android 13 Codec2 overlay while the Waydroid container is stopped."""
import argparse
import configparser
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import tempfile
import time


def atomic_write(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.codec2-', delete=False) as stream:
            name = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(name, path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        if name is not None:
            name.unlink(missing_ok=True)


def check_elf(path, data):
    if data[:4] != b'\x7fELF':
        return
    if len(data) < 64 or data[4:6] != b'\x02\x01' or struct.unpack_from('<H', data, 18)[0] != 183:
        raise ValueError('Expected a little-endian AArch64 ELF: ' + str(path))
    phoff, shoff = struct.unpack_from('<QQ', data, 32)
    phsize, phnum, shsize, shnum = struct.unpack_from('<HHHH', data, 54)
    if phoff + phsize * phnum > len(data) or shoff + shsize * shnum > len(data):
        raise ValueError('Truncated ELF tables: ' + str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--overlay', type=Path, default=Path('/var/lib/waydroid/overlay'))
    parser.add_argument('--config', type=Path, default=Path('/var/lib/waydroid/waydroid.cfg'))
    parser.add_argument('--base-properties', type=Path,
                        default=Path('/var/lib/waydroid/waydroid_base.prop'))
    parser.add_argument('--backup', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--include-camera', action='store_true',
                        help='Also install the matched Android 13 camera provider overlay')
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    sources = [here / 'codec2/overlay']
    if args.include_camera:
        sources.append(here / 'camera/overlay')
    hashes = {}
    for line in (here / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split(None, 1)
        hashes[name.strip()] = digest
    files = []
    overlay = args.overlay.resolve()
    paths = [(source, path) for source in sources for path in sorted(source.rglob('*'))]
    for source, path in paths:
        if path.is_dir():
            continue
        if path.is_symlink():
            raise ValueError('Unexpected source symlink: ' + str(path))
        data = path.read_bytes()
        key = 'waydroid/' + str(path.relative_to(here))
        if hashlib.sha256(data).hexdigest() != hashes.get(key):
            raise ValueError('Checksum mismatch: ' + key)
        check_elf(path, data)
        destination = overlay / path.relative_to(source)
        if not destination.parent.resolve().is_relative_to(overlay):
            raise ValueError('Destination escapes the overlay: ' + str(destination))
        mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
        files.append((destination, data, mode))
    properties = dict(line.split('=', 1) for line in (here / 'codec2.properties').read_text().splitlines()
                      if line and not line.startswith('#'))
    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = str
    config.read_string(args.config.read_text())
    if config.get('waydroid', 'arch', fallback='aarch64') not in ('aarch64', 'arm64', 'arm64_only'):
        parser.error('This overlay requires Android 13 ARM64')
    if not config.has_section('properties'):
        config.add_section('properties')
    for key, value in properties.items():
        config.set('properties', key, value)
    config.remove_option('properties', 'ro.vendor.v4l2_codec2.min_input_buffer_size')
    output = io.StringIO()
    config.write(output)
    files.append((args.config, output.getvalue().encode(), stat.S_IMODE(args.config.stat().st_mode)))
    lines = args.base_properties.read_text().splitlines()
    values = dict(properties)
    new_lines = []
    for line in lines:
        key = line.partition('=')[0].strip()
        if key == 'ro.vendor.v4l2_codec2.min_input_buffer_size':
            continue
        if key in properties:
            new_lines.append(key + '=' + properties[key])
            values.pop(key, None)
        else:
            new_lines.append(line)
    new_lines.extend(key + '=' + value for key, value in values.items())
    files.append((args.base_properties, ('\n'.join(new_lines) + '\n').encode(),
                  stat.S_IMODE(args.base_properties.stat().st_mode)))
    for path, data, _mode in files:
        print(path, len(data), hashlib.sha256(data).hexdigest())
    if args.dry_run:
        return
    if os.geteuid() != 0:
        parser.error('Run as root after stopping the user session and container')
    result = subprocess.run(['lxc-info', '-P', '/var/lib/waydroid/lxc', '-n', 'waydroid', '-sH'],
                            capture_output=True, text=True, timeout=5, check=True)
    if result.stdout.strip() != 'STOPPED':
        parser.error('Stop the Waydroid session and container before installation')
    backup = args.backup or Path('/var/backups') / ('vermeer-codec2-' + str(time.time_ns()))
    backup.mkdir(parents=True, exist_ok=False)
    records = []
    for index, (path, data, mode) in enumerate(files):
        record = {'path': str(path), 'existed': path.exists() or path.is_symlink()}
        if path.is_symlink():
            record['symlink'] = os.readlink(path)
        elif path.exists():
            record['copy'] = str(index)
            record['mode'] = stat.S_IMODE(path.stat().st_mode)
            atomic_write(backup / str(index), path.read_bytes(), record['mode'])
        records.append(record)
        atomic_write(backup / 'restore.json', (json.dumps(records, indent=2) + '\n').encode(), 0o600)
        atomic_write(path, data, mode)
        if path.read_bytes() != data:
            raise OSError('Installed content differs: ' + str(path))
    os.sync()
    print('Installed. Backup:', backup)
    print('Start the container and user session to check the HAL.')


if __name__ == '__main__':
    main()
