#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the pinned Iris VA-API runtime without installing it on the host."""
import argparse
import json
from pathlib import Path
import os
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--build', type=Path, default=Path('build-vaapi'))
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--apk', action='store_true', help='Package with Alpine apk mkpkg')
    args = parser.parse_args()
    lock = json.loads((Path(__file__).parent / 'source.lock').read_text())
    source, build = args.source.resolve(), args.build.resolve()
    revision = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != lock['revision']:
        parser.error('Source revision does not match source.lock')
    if subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no']):
        parser.error('Tracked upstream sources were modified')
    stage = build / 'stage'
    if stage.exists():
        parser.error('Stage already exists; use a fresh build directory for packaging')
    options = ['--prefix=/usr', '--libdir=lib', '--buildtype=release',
               '-Dgpu_copy=disabled', '-Dcdsp_vpp=disabled',
               '-Dvulkan_vpp=disabled', '-Dv4l2_symlink=false', '-Dtests=false']
    if (build / 'meson-private/coredata.dat').exists():
        options += ['--reconfigure']
    subprocess.run(['meson', 'setup', str(build), str(source), *options], check=True)
    subprocess.run(['meson', 'compile', '-C', str(build), '-j', str(args.jobs)], check=True)
    subprocess.run(['meson', 'install', '-C', str(build), '--no-rebuild'],
                   env={**os.environ, 'DESTDIR': str(stage)}, check=True)
    if args.apk:
        package = build / ('qcom-va-driver-' + lock['apk_version'] + '.apk')
        subprocess.run(['apk', 'mkpkg', '--arch', 'aarch64',
                        '--info', 'name:qcom-va-driver',
                        '--info', 'version:' + lock['apk_version'],
                        '--info', 'license:MIT',
                        '--info', 'description:Qualcomm Iris VA-API backend for Vermeer',
                        '--info', 'depends:libva libdrm libstdc++ libgcc musl',
                        '--files', str(stage), '--output', str(package)], check=True)
        print('Unsigned local package:', package)
    print('Runtime:', stage)


if __name__ == '__main__':
    main()
