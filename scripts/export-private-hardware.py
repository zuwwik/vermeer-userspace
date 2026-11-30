#!/usr/bin/env python3
"""Export only this phone's firmware, SSC profile and factory FP calibration."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile


def main():
    if b'xiaomi,vermeer' not in Path('/proc/device-tree/compatible').read_bytes().split(b'\0'):
        raise SystemExit('This exporter is for Vermeer only')
    files = {}
    firmware = Path('/lib/firmware')
    custom = Path('/sys/module/firmware_class/parameters/path').read_text().strip()
    release = Path('/proc/sys/kernel/osrelease').read_text().strip()
    search = ([Path(custom)] if custom else []) + [
        firmware / 'updates' / release, firmware / 'updates', firmware / release, firmware]
    def add(source, destination):
        if source.is_file():
            files[destination] = source.resolve()
    def add_firmware(name):
        for directory in search:
            source = directory / name
            if source.is_file():
                add(source, 'lib/firmware/' + name)
                return
    def tree(source, destination):
        if source.is_dir():
            for path in source.rglob('*'):
                if path.is_file() and not path.is_symlink():
                    add(path, destination + '/' + str(path.relative_to(source)))
    names = set()
    for directory in search:
        for name in ('qcom/sm8550', 'qcom/vpu', 'ath12k/WCN7850', 'qca'):
            source = directory / name
            if source.is_dir():
                names.update(str(path.relative_to(directory)) for path in source.rglob('*') if path.is_file())
        if directory.is_dir():
            names.update(path.name for path in directory.iterdir() if re.fullmatch(
                r'(?:adsp|adsp_dtb|cdsp|cdsp_dtb)(?:\.(?:mdt|mbn|b[0-9]{2})|[rs]|ua)?(?:\.jsn)?', path.name))
    names.update(('qcom/a740_sqe.fw', 'qcom/gmu_gen70200.bin', 'goodix/gfvermeer.elf'))
    for name in sorted(names):
        add_firmware(name)
    # Read the effective ExecStart, including drop-ins, rather than guessing its old directory name.
    import subprocess
    command = subprocess.check_output(['systemctl', 'show', '-p', 'ExecStart', '--value',
                                       'hexagonrpcd-adsp-rootpd.service'], text=True)
    match = re.search(r' -R ([^ ;}]+)', command)
    if not match:
        raise SystemExit('Cannot identify the effective native SSC profile')
    profile = Path(match.group(1))
    for name in ('dsp', 'odm', 'socinfo', 'sensors/config'):
        tree(profile / name, 'usr/share/qcom/sm8550/Xiaomi/vermeer/' + name)
    add(profile / 'sensors/sns_reg.conf', 'usr/share/qcom/sm8550/Xiaomi/vermeer/sensors/sns_reg.conf')
    state = (profile / 'sensors/state').resolve(strict=True)
    tree(state, 'var/lib/hexagonrpcd/vermeer-native')
    tree(Path('/usr/local/share/vermeer-fingerprint/calibration'), 'usr/local/share/vermeer-fingerprint/calibration')
    if not any(name.endswith('adsp.mbn') for name in files) or not any('gfvermeer.elf' in name for name in files):
        raise SystemExit('Required ADSP/Goodix firmware absent; refusing an incomplete export')
    manifest = []
    with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz') as archive:
        for number, (destination, source) in enumerate(sorted(files.items())):
            data = source.read_bytes()
            name = 'files/' + str(number)
            header = tarfile.TarInfo(name)
            header.size = len(data)
            header.mode = 0o600
            archive.addfile(header, io.BytesIO(data))
            manifest.append({'source': name, 'destination': destination,
                             'sha256': hashlib.sha256(data).hexdigest()})
        data = (json.dumps(manifest, indent=2) + '\n').encode()
        header = tarfile.TarInfo('inputs.json')
        header.size = len(data)
        header.mode = 0o600
        archive.addfile(header, io.BytesIO(data))


if __name__ == '__main__':
    main()
