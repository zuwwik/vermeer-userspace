#!/usr/bin/env python3
"""Validate staged architecture, libc and manifest before packaging/installing."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import struct


def check(bundle):
    bundle = Path(bundle).resolve()
    manifest = json.loads((bundle / 'manifest.json').read_text())
    root = bundle / 'rootfs'
    seen = set()
    needed = {}
    for item in manifest['files']:
        name = PurePosixPath(item['path'])
        if name.is_absolute() or '..' in name.parts or not name.parts or str(name) in seen:
            raise ValueError('Invalid/duplicate manifest path: ' + str(name))
        if 'sysroot' in name.parts or 'sdk-input' in name.parts:
            raise ValueError('Build SDK directory in installed payload: ' + str(name))
        seen.add(str(name))
        path = root / str(name)
        if not path.parent.resolve().is_relative_to(root.resolve()):
            raise ValueError('Source parent escapes rootfs: ' + str(name))
        if 'symlink' in item:
            if not path.is_symlink() or path.readlink().as_posix() != item['symlink']:
                raise ValueError('Symlink mismatch: ' + str(name))
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError('Expected regular file: ' + str(name))
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Checksum mismatch: ' + str(name))
        if data[:4] != b'\x7fELF':
            continue
        # Firmware and DSP/TA calibration execute on other processors or are data.
        # ELF magic in a Hexagon .so / MDT does not make it a native ARM64 library.
        if str(name).startswith(('lib/firmware/', 'usr/lib/firmware/',
                                 'usr/share/qcom/sm8550/Xiaomi/vermeer/',
                                 'usr/local/share/vermeer-fingerprint/calibration/')):
            continue
        if len(data) < 64 or data[4:6] != b'\x02\x01' or struct.unpack_from('<H', data, 18)[0] != 183:
            raise ValueError('Expected little-endian ELF64 AArch64: ' + str(name))
        phoff, shoff = struct.unpack_from('<QQ', data, 32)
        phsize, phnum, shsize, shnum = struct.unpack_from('<HHHH', data, 54)
        if phoff + phsize * phnum > len(data) or shoff + shsize * shnum > len(data):
            raise ValueError('Truncated ELF tables: ' + str(name))
        elf = subprocess.check_output(['readelf', '-h', '-l', '-d', str(path)], text=True, stderr=subprocess.STDOUT)
        if 'AArch64' not in elf:
            raise ValueError('Non-ARM64 ELF: ' + str(name))
        android = str(name).startswith('usr/local/share/vermeer-waydroid/')
        if not android:
            wrong = 'ld-linux-aarch64' if manifest['libc'] == 'musl' else 'ld-musl-aarch64'
            if wrong in elf or '/system/bin/linker' in elf:
                raise ValueError('Wrong libc: ' + str(name))
            if manifest['libc'] == 'musl' and '[libc.so.6]' in elf:
                raise ValueError('glibc shared library in musl bundle: ' + str(name))
            if manifest['libc'] == 'glibc' and 'libc.musl-' in elf:
                raise ValueError('musl shared library in glibc bundle: ' + str(name))
        needed[str(name)] = [line.split('[', 1)[1].split(']', 1)[0] for line in elf.splitlines()
                             if '(NEEDED)' in line]
    actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()}
    if actual != seen:
        raise ValueError('Unmanifested/missing files: ' + str(sorted(actual ^ seen)))
    required = {
        'sensors': ('usr/lib/udev/rules.d/80-iio-sensor-proxy.rules',
                    'usr/share/polkit-1/actions/net.hadess.SensorProxy.policy'),
        'fingerprint': ('usr/share/applications/org.vermeer.Fingerprint.desktop',),
        'plasma-camera': ('usr/local/bin/plasma-camera',
                          'usr/local/share/applications/org.kde.plasma.camera.desktop'),
    }
    for component in manifest['components']:
        for name in required.get(component, ()):
            if name not in seen:
                raise ValueError('Missing runtime integration for ' + component + ': ' + name)
    if 'sensors' in manifest['components'] and manifest['init'] == 'systemd':
        if 'usr/lib/systemd/system/iio-sensor-proxy.service' not in seen:
            raise ValueError('Missing systemd sensor service')
    return manifest, needed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('bundle', type=Path)
    a = p.parse_args()
    manifest, needed = check(a.bundle)
    (a.bundle / 'dependencies.json').write_text(json.dumps(needed, indent=2) + '\n')
    print('PASS:', len(manifest['files']), 'manifest files; architecture/libc checks')


if __name__ == '__main__':
    main()
