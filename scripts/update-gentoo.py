#!/usr/bin/env python3
"""Check or update Gentoo on the phone or in the prepared image tree."""

import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]
MIRRORS = 'https://distfiles.gentoo.org https://gentoo.osuosl.org'


def run(command, **kwargs):
    print('+', ' '.join(map(str, command)), flush=True)
    return subprocess.run(list(map(str, command)), check=True, **kwargs)


def installed(root):
    result = {}
    database = root / 'var/db/pkg'
    for category in database.iterdir():
        if not category.is_dir():
            continue
        for package in category.iterdir():
            build_time = package / 'BUILD_TIME'
            if build_time.is_file():
                result[str(package.relative_to(database))] = build_time.read_text().strip()
    return result


def flatpak_refs(root):
    installation = root / 'var/lib/flatpak'
    return sorted((str(path.relative_to(installation)), os.readlink(path))
                  for kind in ('app', 'runtime')
                  for path in (installation / kind).glob('*/*/*/active')
                  if path.is_symlink())


def update_target(args):
    if os.geteuid() != 0:
        raise SystemExit('Run phone updates with sudo.')
    if not Path('/etc/gentoo-release').is_file() or platform.machine() != 'aarch64':
        raise SystemExit('Expected the ARM64 Gentoo phone or its ARM64 chroot.')
    environment = dict(os.environ, GENTOO_MIRRORS=MIRRORS)
    if args.make_jobs:
        environment['MAKEOPTS'] = '-j' + str(args.make_jobs)
    if args.cache:
        cache = args.cache.resolve()
        cache.mkdir(parents=True, exist_ok=True)
        environment['PKGDIR'] = str(cache)
    if args.sync:
        run(['emerge-webrsync'], env=environment)
    command = ['emerge', '--ignore-default-opts', '--jobs=1', '--autounmask=n',
               '--update', '--deep', '--with-bdeps=n', '--usepkg=n', '--getbinpkg=n']
    if args.apply:
        before = installed(Path('/'))
        if args.cache:
            command.append('--buildpkg')
        run([*command, '@world'], env=environment)
        after = installed(Path('/'))
        changed = sorted(name for name, timestamp in after.items()
                         if before.get(name) != timestamp)
        print(json.dumps({'changed_packages': changed}, indent=2), flush=True)
    else:
        run([*command, '--pretend', '@world'], env=environment)
    if args.flatpak:
        command = ['flatpak', '--system']
        if args.apply:
            run([*command, 'update', '--noninteractive'])
        else:
            run([*command, 'remote-ls', '--updates', '--arch=aarch64',
                 '--columns=application,branch,commit', 'flathub'])


def update_image(args):
    config = args.config.resolve()
    if not args.inside_namespace:
        lock_path = PROJECT / json.loads(config.read_text())['work_dir'] / 'build.lock'
        if not lock_path.resolve().is_relative_to(PROJECT):
            raise SystemExit('The build directory must be inside this project.')
        lock = lock_path.open('a')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Another build or image shell is using this tree.')
        command = ['unshare', '--mount', '--pid', '--mount-proc', '--uts', '--ipc', '--fork',
                   '--kill-child', '--propagation', 'private', '--user']
        if os.geteuid() == 0:
            command.extend(['--map-users=0:0:65536', '--map-groups=0:0:65536'])
        else:
            command.extend(['--map-auto', '--map-root-user'])
        command.extend([sys.executable, str(Path(__file__).resolve()), 'image',
                        '--config', str(config), '--inside-namespace'])
        for name in ('sync', 'apply', 'flatpak'):
            if getattr(args, name):
                command.append('--' + name)
        if args.cache:
            command.extend(['--cache', str(args.cache.resolve())])
        if args.make_jobs:
            command.extend(['--make-jobs', str(args.make_jobs)])
        run(command)
        return

    sys.path.insert(0, str(PROJECT / 'scripts'))
    spec = importlib.util.spec_from_file_location('gentoo_rootfs',
                                                 PROJECT / 'scripts/gentoo-rootfs.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    builder = module.Gentoo(json.loads(config.read_text()))
    module.namespace_setup(builder.work)
    before = installed(builder.root)
    resolver = builder.root / 'etc/resolv.conf'
    saved_resolver = resolver.read_bytes()
    command = ['/usr/bin/python3',
               '/opt/vermeer-build-rootfs-files/scripts/update-gentoo.py', 'phone']
    for name in ('sync', 'apply'):
        if getattr(args, name):
            command.append('--' + name)
    if args.cache:
        cache = args.cache.resolve()
        if not cache.is_relative_to(PROJECT):
            raise SystemExit('The image package cache must be inside this project.')
        command.extend(['--cache', str(Path('/opt/vermeer-build-rootfs-files') /
                                      cache.relative_to(PROJECT))])
    if args.make_jobs:
        command.extend(['--make-jobs', str(args.make_jobs)])
    try:
        resolver.write_bytes(Path('/etc/resolv.conf').read_bytes())
        builder.chroot(command)
    finally:
        resolver.write_bytes(saved_resolver)
        if before != installed(builder.root):
            builder.state['completed'] = [phase for phase in builder.state['completed']
                                          if phase not in ('finalize', 'uboot', 'images')]
            builder.save()
    if args.flatpak:
        if args.apply:
            before_flatpak = flatpak_refs(builder.root)
            try:
                builder.run_flatpak(['--system', 'update', '--noninteractive'])
            finally:
                if before_flatpak != flatpak_refs(builder.root):
                    builder.state['completed'] = [phase for phase in builder.state['completed']
                                                  if phase not in ('finalize', 'uboot', 'images')]
                    builder.save()
        else:
            builder.run_flatpak(['--system', 'remote-ls', '--updates', '--arch=aarch64',
                                 '--columns=application,branch,commit', 'flathub'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=('phone', 'image'))
    parser.add_argument('--sync', action='store_true', help='Refresh the signed Portage snapshot')
    parser.add_argument('--apply', action='store_true', help='Install available version updates')
    parser.add_argument('--flatpak', action='store_true', help='Also check or update system Flatpaks')
    parser.add_argument('--cache', type=Path, help='Keep locally built binary packages in this directory')
    parser.add_argument('--make-jobs', type=int, help='Override MAKEOPTS for this invocation only')
    parser.add_argument('--config', type=Path, default=PROJECT / 'config.gentoo-refresh.local.json')
    parser.add_argument('--inside-namespace', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.make_jobs is not None and args.make_jobs < 1:
        parser.error('--make-jobs must be positive')
    if args.target == 'image':
        update_image(args)
    else:
        update_target(args)


if __name__ == '__main__':
    main()
