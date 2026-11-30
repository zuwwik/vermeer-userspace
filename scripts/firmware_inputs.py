"""Install and verify the firmware selected from a working Vermeer device."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import time

MANIFEST = 'usr/share/vermeer/firmware-manifest.json'
REQUIRED = ('adsp.mbn', 'adsp_dtb.mbn', 'cdsp.mbn', 'cdsp_dtb.mbn',
            'qcom/a740_sqe.fw', 'qcom/gmu_gen70200.bin', 'qcom/sm8550/a740_zap.mbn',
            'qcom/vpu/vpu30_4v.mbn', 'ath12k/WCN7850/hw2.0/amss.bin',
            'ath12k/WCN7850/hw2.0/board-2.bin', 'goodix/gfvermeer.elf',
            'qcom/sm8550/xiaomi/vermeer/CAMERA_ICP.mbn',
            'qcom/sm8550/aw882xx_acf.bin', 'qcom/sm8550/aw_cali.bin',
            'qca/hmtbtfw20.tlv', 'qca/hmtnv20.bin')


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def load(directory):
    directory = directory.resolve(strict=True)
    records = {}
    for item in json.loads((directory / 'inputs.json').read_text()):
        name = PurePosixPath(item['destination'])
        if name.is_absolute() or '..' in name.parts:
            raise ValueError('Invalid private input destination')
        prefix = next((p for p in ('lib/firmware/', 'usr/lib/firmware/') if str(name).startswith(p)), None)
        if prefix is None:
            continue
        relative = str(name)[len(prefix):]
        if not relative:
            raise ValueError('Firmware input must name a file')
        source = directory / item['source']
        if source.is_symlink() or not source.resolve().is_relative_to(directory) or not source.is_file():
            raise ValueError('Firmware input escapes its private export')
        if not re.fullmatch('[0-9a-f]{64}', item['sha256']) or digest(source) != item['sha256']:
            raise ValueError('Firmware input checksum mismatch: ' + relative)
        record = dict(path='usr/lib/firmware/' + relative, source=source, sha256=item['sha256'])
        if relative in records and records[relative]['sha256'] != record['sha256']:
            raise ValueError('Conflicting firmware aliases: ' + relative)
        records[relative] = record
    missing = set(REQUIRED) - records.keys()
    if missing:
        raise ValueError('Incomplete device firmware export: ' + ', '.join(sorted(missing)))
    return [records[name] for name in sorted(records)]


def target(root, name):
    root = root.resolve(strict=True)
    if root == Path('/'):
        raise ValueError('Only an offline rootfs is accepted')
    path = root / name
    if not path.parent.resolve().is_relative_to(root) or path.is_symlink():
        raise ValueError('Firmware destination escapes the offline rootfs: ' + name)
    if path.exists() and not path.is_file():
        raise ValueError('Firmware destination is not a regular file: ' + name)
    return path


def manifest(records):
    return {item['path']: item['sha256'] for item in records}


def install(root, records):
    backup = root / 'var/backups/vermeer-firmware' / str(time.time_ns())
    for item in records:
        path = target(root, item['path'])
        if path.exists() and digest(path) == item['sha256']:
            continue
        if path.exists():
            saved = backup / item['path']
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.vermeer-firmware-', delete=False) as stream:
                temporary = Path(stream.name)
                with item['source'].open('rb') as source:
                    shutil.copyfileobj(source, stream)
                stream.flush()
                os.fchmod(stream.fileno(), 0o644)
                os.fsync(stream.fileno())
            if digest(temporary) != item['sha256']:
                raise ValueError('Firmware input changed during installation: ' + item['path'])
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    path = target(root, MANIFEST)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest(records), indent=2) + '\n')
    path.chmod(0o644)
    verify(root, records)


def verify(root, records):
    path = target(root, MANIFEST)
    if not path.is_file() or json.loads(path.read_text()) != manifest(records):
        raise ValueError('Firmware snapshot changed; rerun the firmware phase explicitly')
    for item in records:
        path = target(root, item['path'])
        if not path.is_file() or digest(path) != item['sha256']:
            raise ValueError('Pinned device firmware changed: ' + item['path'])
    if any((root / 'var/db/pkg/sys-kernel').glob('linux-firmware-*')):
        raise ValueError('The generic linux-firmware package is still installed')
    print('Verified device firmware:', len(records), 'files; generic linux-firmware absent', flush=True)
