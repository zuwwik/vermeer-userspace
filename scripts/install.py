#!/usr/bin/env python3
"""Install/restore a verified BSP in an offline rootfs, with per-file backups."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('check_tree', ROOT / 'scripts/check-tree.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def destination(root, name):
    name = PurePosixPath(name)
    if name.is_absolute() or '..' in name.parts or not name.parts:
        raise ValueError('Invalid destination: ' + str(name))
    if name.parts[0] in ('dev', 'proc', 'sys', 'run'):
        raise ValueError('Runtime path forbidden: ' + str(name))
    path = root / str(name)
    if not path.parent.resolve().is_relative_to(root):
        raise ValueError('Destination escapes offline rootfs: ' + str(name))
    return path


def digest(path):
    if path.is_symlink():
        return 'link:' + os.readlink(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def atomic(path, data, mode=0o644, uid=None, gid=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.vermeer-', delete=False) as f:
            temp = Path(f.name)
            f.write(data)
            f.flush()
            os.fchmod(f.fileno(), mode)
            if uid is not None and os.geteuid() == 0:
                os.fchown(f.fileno(), uid, gid)
            os.fsync(f.fileno())
        os.replace(temp, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def link(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name('.vermeer-link-' + str(time.time_ns()))
    temp.symlink_to(value)
    os.replace(temp, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rootfs', type=Path, required=True)
    p.add_argument('--bundle', type=Path)
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--replace-existing', action='store_true', help='Allow reviewed file conflicts; backups remain mandatory')
    p.add_argument('--restore', type=Path, help='Backup directory, instead of --bundle')
    a = p.parse_args()
    if not a.bundle and not a.restore:
        config = json.loads((ROOT / 'config.json').read_text())
        a.bundle = ROOT / config['output']
    root = a.rootfs.resolve(strict=True)
    if root == Path('/') or not root.is_dir():
        p.error('Only an offline target rootfs is accepted, never /')
    if bool(a.bundle) == bool(a.restore):
        p.error('Choose exactly one of --bundle or --restore')
    if a.restore:
        records = json.loads((a.restore / 'restore.json').read_text())
        for record in reversed(records):
            path = destination(root, record['path'])
            if digest(path) != record['installed']:
                raise ValueError('File changed since installation; preserve it before restore: ' + str(path))
            if record['old'] and not record['old'].startswith('link:'):
                if not record['copy'].isdigit():
                    raise ValueError('Invalid backup filename')
                if hashlib.sha256((a.restore / record['copy']).read_bytes()).hexdigest() != record['old']:
                    raise ValueError('Damaged backup: ' + record['path'])
        for record in reversed(records):
            path = destination(root, record['path'])
            print('RESTORE', path)
            if a.dry_run:
                continue
            if record['old'] is None:
                path.unlink(missing_ok=True)
            elif record['old'].startswith('link:'):
                link(path, record['old'][5:])
            else:
                saved = a.restore / record['copy']
                if hashlib.sha256(saved.read_bytes()).hexdigest() != record['old']:
                    raise ValueError('Damaged backup: ' + str(saved))
                atomic(path, saved.read_bytes(), record['mode'], record['uid'], record['gid'])
        if not a.dry_run:
            os.sync()
        return
    manifest, _needed = checker.check(a.bundle)
    if manifest['libc'] == 'musl':
        loader = root / 'lib/ld-musl-aarch64.so.1'
    else:
        loader = root / 'lib/ld-linux-aarch64.so.1'
    # Absolute symlinks are interpreted inside the target, not against the host.
    if loader.is_symlink() and os.readlink(loader).startswith('/'):
        loader = root / os.readlink(loader).lstrip('/')
    if not loader.exists():
        p.error('Target rootfs lacks the selected ARM64 libc loader: ' + str(loader))
    header = loader.read_bytes()[:64]
    if len(header) < 64 or header[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', header, 18)[0] != 183:
        p.error('Target libc loader is not an AArch64 ELF64')
    records = []
    conflicts = []
    for item in manifest['files']:
        path = destination(root, item['path'])
        if path.exists() and not path.is_file() and not path.is_symlink():
            raise ValueError('Refusing to replace a directory/device: ' + str(path))
        desired = 'link:' + item['symlink'] if 'symlink' in item else item['sha256']
        old = digest(path)
        print('KEEP' if old == desired else 'REPLACE' if old else 'ADD', item['path'])
        if old == desired:
            continue
        if old:
            conflicts.append(item['path'])
        record = {'path': item['path'], 'installed': desired, 'old': old}
        if old:
            st = path.lstat()
            record.update(mode=stat.S_IMODE(st.st_mode), uid=st.st_uid, gid=st.st_gid)
        records.append((record, item))
    print('Conflicting files:', len(conflicts))
    if conflicts and not a.replace_existing:
        if a.dry_run:
            print('Review package ownership (equery belongs) before --replace-existing.')
        else:
            p.error('Existing files differ; inspect --dry-run and package ownership first')
    if a.dry_run:
        return
    backup = root / 'var/backups/vermeer-bsp' / str(time.time_ns())
    backup.mkdir(parents=True, mode=0o700)
    saved = []
    for index, (record, item) in enumerate(records):
        path = destination(root, item['path'])
        if record['old'] and not record['old'].startswith('link:'):
            record['copy'] = str(index)
            atomic(backup / str(index), path.read_bytes(), record['mode'])
        saved.append(record)
        atomic(backup / 'restore.json', (json.dumps(saved, indent=2) + '\n').encode(), 0o600)
        if 'symlink' in item:
            link(path, item['symlink'])
        else:
            data = (a.bundle / 'rootfs' / item['path']).read_bytes()
            atomic(path, data, item['mode'], record.get('uid', 0), record.get('gid', 0))
    os.sync()
    print('Installed. Rollback:', backup)
    print('No services started; no partition table, boot image or factory data changed.')


if __name__ == '__main__':
    main()
