#!/usr/bin/env python3
"""Build a matched kernel/DTB/module set; never flash a device."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from build import Build, ROOT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, default=ROOT / 'config.json')
    p.add_argument('--btrfs', action='store_true', help='Enable built-in Btrfs and generic initramfs support')
    p.add_argument('--disable-modem', action='store_true', help='Disable MPSS and cellular IPA only in the personal output DTB')
    p.add_argument('--camera-loopback', action='store_true', help='Build the pinned external v4l2loopback module for this kernel')
    p.add_argument('--waydroid', action='store_true', help='Include Android 13 legacy netfilter and traffic-control modules')
    a = p.parse_args()
    c = json.loads(a.config.read_text())
    b = Build(c)
    b.work.mkdir(parents=True, exist_ok=True)
    s = b.source('kernel')
    flavor = ('kernel-btrfs' if a.btrfs else 'kernel-stable') + ('-waydroid' if a.waydroid else '')
    out = b.work / flavor
    out.mkdir(exist_ok=True)
    identity = {'revision': b.lock['kernel']['revision'], 'btrfs': a.btrfs,
                'config': hashlib.sha256((ROOT / 'configs/kernel/vermeer-stable.config').read_bytes()).hexdigest(),
                'vpn_config': hashlib.sha256((ROOT / 'configs/kernel/vpn.config').read_bytes()).hexdigest(),
                'camera_loopback': a.camera_loopback, 'disable_modem': a.disable_modem}
    if a.waydroid:
        identity['waydroid_config'] = hashlib.sha256((ROOT / 'configs/kernel/waydroid.config').read_bytes()).hexdigest()
    stamp = out / 'vermeer-build.json'
    if stamp.exists() and json.loads(stamp.read_text()) != identity:
        raise ValueError('Kernel build options changed; select a fresh build/output directory')
    stamp.write_text(json.dumps(identity, indent=2) + '\n')
    shutil.copy2(ROOT / 'configs/kernel/vermeer-stable.config', out / '.config')
    env = {**os.environ, 'KBUILD_BUILD_USER': 'zuwwiks', 'KBUILD_BUILD_HOST': 'vermeer-builder'}
    command = ['make', '-C', str(s), 'O=' + str(out), 'ARCH=arm64', 'CROSS_COMPILE=' + b.prefix, 'LOCALVERSION=']
    def run(args):
        subprocess.run([str(v) for v in args], check=True, env=env)
    run([s / 'scripts/kconfig/merge_config.sh', '-m', '-O', out, out / '.config',
         ROOT / 'configs/kernel/vpn.config'])
    run([s / 'scripts/config', '--file', out / '.config', '--set-str', 'LOCALVERSION', '-vermeer-stable',
         '--disable', 'LOCALVERSION_AUTO'])
    if a.btrfs:
        run([s / 'scripts/config', '--file', out / '.config', '--enable', 'BTRFS_FS',
             '--enable', 'BTRFS_FS_POSIX_ACL',
             '--enable', 'BLK_DEV_INITRD', '--enable', 'RD_GZIP', '--enable', 'RD_ZSTD',
             '--enable', 'DEVTMPFS', '--enable', 'DEVTMPFS_MOUNT',
             '--disable', 'LOCALVERSION_AUTO'])
    if a.waydroid:
        run([s / 'scripts/kconfig/merge_config.sh', '-m', '-O', out, out / '.config',
             ROOT / 'configs/kernel/waydroid.config'])
    run(command + ['olddefconfig'])
    configured = set((out / '.config').read_text().splitlines())
    vpn_options = set((ROOT / 'configs/kernel/vpn.config').read_text().splitlines())
    if not vpn_options <= configured:
        raise ValueError('Unsupported VPN kernel options: ' + ', '.join(sorted(vpn_options - configured)))
    if a.waydroid:
        configured = set((out / '.config').read_text().splitlines())
        expected = set((ROOT / 'configs/kernel/waydroid.config').read_text().splitlines())
        missing = expected - configured
        if missing:
            raise ValueError('Unsupported Waydroid kernel options: ' + ', '.join(sorted(missing)))
    run(command + ['-j' + b.jobs, 'Image.gz', 'dtbs', 'modules'])
    release = subprocess.check_output(command + ['-s', 'kernelrelease'], env=env, text=True).strip().splitlines()[-1]
    dist = b.output / flavor
    dist.mkdir(parents=True, exist_ok=True)
    run(command + ['modules_install', 'INSTALL_MOD_PATH=' + str(dist / 'rootfs')])
    if a.camera_loopback:
        loopback = b.source('v4l2loopback')
        run(command + ['M=' + str(loopback), 'modules'])
        run(command + ['M=' + str(loopback), 'modules_install', 'INSTALL_MOD_PATH=' + str(dist / 'rootfs')])
    for path in (dist / 'rootfs').rglob('*'):
        if path.is_symlink() and path.name in ('source', 'build'):
            path.unlink()
    run(command + ['headers_install', 'INSTALL_HDR_PATH=' + str(dist / 'uapi/usr')])
    shutil.copy2(out / 'arch/arm64/boot/Image.gz', dist / 'Image.gz')
    dtb = dist / 'sm8550-xiaomi-vermeer.dtb'
    shutil.copy2(out / 'arch/arm64/boot/dts/qcom/sm8550-xiaomi-vermeer.dtb', dtb)
    if a.disable_modem:
        # Match the working personal DT: MPSS and its cellular data accelerator.
        # Shared DSPs, GLINK, QRTR, FastRPC and TEE stay enabled.
        for node in ('/soc@0/remoteproc@4080000', '/soc@0/ipa@3f40000'):
            run(['fdtput', '-t', 's', dtb, node, 'status', 'disabled'])
    shutil.copy2(out / '.config', dist / 'kernel.config')
    (dist / 'kernelrelease').write_text(release + '\n')
    hashes = {str(x.relative_to(dist)): hashlib.sha256(x.read_bytes()).hexdigest()
              for x in sorted(dist.rglob('*'))
              if x.is_file() and not x.is_symlink() and x != dist / 'manifest.json'}
    (dist / 'manifest.json').write_text(json.dumps({'revision': b.lock['kernel']['revision'],
        'kernelrelease': release, 'modem_disabled': a.disable_modem, 'btrfs': a.btrfs,
        'waydroid': a.waydroid, 'files': hashes}, indent=2) + '\n')
    print('Kernel set:', dist)


if __name__ == '__main__':
    main()
