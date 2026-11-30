"""Validate the optional build-host compiler before exposing its ARM client."""
import hashlib
import json
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
TOOLS = PROJECT / 'build/host-tools'


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def validate(root):
    manifest = json.loads((TOOLS / 'distcc-offload/manifest.json').read_text())
    if manifest.get('format') != 1:
        raise ValueError('Unsupported compiler offload manifest')
    for base, entries in ((root, manifest['target']), (TOOLS, manifest['tools'])):
        for relative, expected in entries.items():
            path = base / relative
            if Path(relative).is_absolute() or '..' in Path(relative).parts or digest(path) != expected:
                raise ValueError('Compiler offload input changed: ' + relative)
    for relative, expected in manifest['aliases'].items():
        path = TOOLS / relative
        if Path(relative).is_absolute() or '..' in Path(relative).parts or not path.is_symlink() or os.readlink(path) != expected:
            raise ValueError('Compiler offload alias changed: ' + relative)
    return TOOLS / 'distcc-offload/client'


def prepare_client(root, client):
    directory = root / 'run/vermeer-distcc-bin'
    directory.mkdir(parents=True, exist_ok=True)
    wrapper = directory / 'distcc'
    wrapper.write_text('''#!/bin/sh
# Root configure checks and Portage workers share group-writable locks.
umask 002
compiler=${0##*/}
if [ "$compiler" != distcc ]; then
    set -- "$compiler" "$@"
fi
set -f
old_ifs=$IFS
IFS=:
compiler_path=
separator=
for directory in $PATH; do
    [ "$directory" = /usr/lib/distcc/bin ] && continue
    compiler_path=$compiler_path$separator$directory
    separator=:
done
IFS=$old_ifs
PATH=$compiler_path
export PATH
exec /run/vermeer-distcc-client/distcc "$@"
''')
    wrapper.chmod(0o755)
    for path in client.iterdir():
        if path.is_symlink():
            (directory / path.name).symlink_to(os.readlink(path))
    return directory
