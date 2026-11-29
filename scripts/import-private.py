#!/usr/bin/env python3
"""Add explicitly selected, hash-verified personal firmware inputs to a local bundle."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import shutil

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_tools', ROOT / 'scripts/build.py')
tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    a = p.parse_args()
    inputs = a.input.resolve(strict=True)
    stage = a.bundle.resolve() / 'rootfs'
    manifest_path = a.bundle / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    files = json.loads(a.manifest.read_text())
    prepared = []
    seen = set()
    for item in files:
        source = inputs / item['source']
        relative = PurePosixPath(item['destination'])
        allowed = ('lib/firmware/', 'usr/lib/firmware/', 'usr/share/qcom/sm8550/Xiaomi/vermeer/',
                   'usr/local/share/vermeer-fingerprint/calibration/', 'var/lib/hexagonrpcd/vermeer-native/')
        if relative.is_absolute() or '..' in relative.parts or not str(relative).startswith(allowed):
            raise ValueError('Private input outside supported firmware/profile/calibration paths')
        if str(relative) in seen:
            raise ValueError('Duplicate private input destination')
        seen.add(str(relative))
        if source.is_symlink() or not source.resolve().is_relative_to(inputs) or not source.is_file():
            raise ValueError('Expected a regular private input file inside --input')
        if hashlib.sha256(source.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Private input checksum mismatch: ' + str(source))
        dest = stage / str(relative)
        if not dest.parent.resolve().is_relative_to(stage):
            raise ValueError('Destination escapes stage')
        if dest.is_symlink():
            raise ValueError('Refusing to overwrite a staged symlink: ' + str(relative))
        if dest.exists():
            if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == item['sha256']:
                continue
            raise ValueError('Refusing to overwrite a different staged file: ' + str(relative))
        prepared.append((source, dest))
    for source, dest in prepared:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        dest.chmod(0o444 if 'vermeer-fingerprint/calibration' in str(dest) else 0o644)
    state = stage / 'var/lib/hexagonrpcd/vermeer-native'
    if state.is_dir():
        selector = stage / 'usr/share/qcom/sm8550/Xiaomi/vermeer/sensors/state'
        selector.parent.mkdir(parents=True, exist_ok=True)
        target = '/var/lib/hexagonrpcd/vermeer-native'
        if selector.is_symlink() and selector.readlink().as_posix() == target:
            pass
        elif selector.exists() or selector.is_symlink():
            raise ValueError('Conflicting SSC state selector')
        else:
            selector.symlink_to(target, target_is_directory=True)
    manifest['files'] = [tools.file_record(x, stage) for x in sorted(stage.rglob('*'))
                         if x.is_file() or x.is_symlink()]
    manifest['contains_private_inputs'] = True
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print('Local rootfs tree/manifest updated; existing package archives were NOT changed.')
    print('Install this local bundle directory. Do not publish it or private inputs.')


if __name__ == '__main__':
    main()
