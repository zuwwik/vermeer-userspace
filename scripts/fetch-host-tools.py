#!/usr/bin/env python3
"""Extract a verified, local static QEMU without installing packages on the host."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def fetch():
    if platform.machine() != 'x86_64':
        raise ValueError('This pinned emulator is for the requested x86_64 build host')
    item = json.loads((ROOT / 'host-tools.lock').read_text())['qemu-user-amd64']
    output = ROOT / 'build/host-tools'
    output.mkdir(parents=True, exist_ok=True)
    package = output / item['url'].rsplit('/', 1)[1]
    if not package.exists():
        temporary = package.with_suffix('.part')
        with urllib.request.urlopen(item['url'], timeout=60) as response, temporary.open('wb') as stream:
            shutil.copyfileobj(response, stream)
        temporary.replace(package)
    if hashlib.sha256(package.read_bytes()).hexdigest() != item['sha256']:
        raise ValueError('Emulator package checksum mismatch')
    executable = output / 'qemu-aarch64'
    if not executable.exists() or hashlib.sha256(executable.read_bytes()).hexdigest() != item['executable_sha256']:
        members = subprocess.check_output(['ar', 't', str(package)], text=True).splitlines()
        data = next(name for name in members if name.startswith('data.tar.'))
        process = subprocess.Popen(['ar', 'p', str(package), data], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=process.stdout, mode='r|*') as archive:
            for member in archive:
                if member.name.lstrip('./') == 'usr/bin/qemu-aarch64' and member.isfile():
                    data = archive.extractfile(member).read()
                    if hashlib.sha256(data).hexdigest() != item['executable_sha256']:
                        raise ValueError('Extracted emulator checksum mismatch')
                    temporary = executable.with_suffix('.new')
                    temporary.write_bytes(data)
                    temporary.chmod(0o755)
                    temporary.replace(executable)
        if process.wait() != 0 or not executable.exists():
            raise RuntimeError('Could not extract the static emulator')
    return executable


def mtools():
    """Build locally when mcopy is missing, without changing the host packages."""
    if shutil.which('mcopy'):
        return Path(shutil.which('mcopy')).parent
    item = json.loads((ROOT / 'host-tools.lock').read_text())['mtools']
    output = ROOT / 'build/host-tools'
    output.mkdir(parents=True, exist_ok=True)
    archive = output / item['url'].rsplit('/', 1)[1]
    if not archive.exists():
        temporary = archive.with_suffix('.part')
        with urllib.request.urlopen(item['url'], timeout=60) as response, temporary.open('wb') as stream:
            shutil.copyfileobj(response, stream)
        temporary.replace(archive)
    if hashlib.sha512(archive.read_bytes()).hexdigest() != item['sha512']:
        raise ValueError('GNU mtools source checksum mismatch')
    prefix = output / ('mtools-' + item['version'] + '-local')
    binary = prefix / 'bin/mcopy'
    if not binary.exists():
        source = output / ('mtools-' + item['version'])
        if not source.exists():
            # libarchive's tar reads lzip without a separately installed lzip.
            subprocess.run(['bsdtar', '-xf', str(archive), '-C', str(output)], check=True)
        subprocess.run(['./configure', '--prefix=' + str(prefix), '--without-x'], cwd=source, check=True)
        subprocess.run(['make', '-j2'], cwd=source, check=True)
        subprocess.run(['make', 'install'], cwd=source, check=True)
    subprocess.run([str(binary), '-V'], check=True)
    return binary.parent


def btrfs_tools():
    """Avoid mkfs 7.0's corrupt incompressible extents with --rootdir --compress."""
    executable = shutil.which('mkfs.btrfs')
    if executable:
        version = subprocess.check_output([executable, '--version'], text=True)
        match = re.search(r'v(\d+)\.(\d+)', version)
        if match and tuple(map(int, match.groups())) >= (7, 1):
            return Path(executable).parent
    item = json.loads((ROOT / 'host-tools.lock').read_text())['btrfs-progs']
    output = ROOT / 'build/host-tools'
    output.mkdir(parents=True, exist_ok=True)
    archive = output / item['url'].rsplit('/', 1)[1]
    if not archive.exists():
        temporary = archive.with_suffix('.part')
        with urllib.request.urlopen(item['url'], timeout=60) as response, temporary.open('wb') as stream:
            shutil.copyfileobj(response, stream)
        temporary.replace(archive)
    if hashlib.sha512(archive.read_bytes()).hexdigest() != item['sha512']:
        raise ValueError('btrfs-progs source checksum mismatch')
    prefix = output / ('btrfs-progs-' + item['version'] + '-local')
    if not all((prefix / 'bin' / name).is_file() for name in ('mkfs.btrfs', 'btrfs')):
        source = output / ('btrfs-progs-v' + item['version'])
        if not source.exists():
            subprocess.run(['tar', '-xf', str(archive), '-C', str(output)], check=True)
        subprocess.run(['./configure', '--prefix=' + str(prefix), '--disable-documentation',
                        '--disable-python', '--disable-convert', '--disable-libudev',
                        '--disable-zoned'], cwd=source, check=True)
        subprocess.run(['make', '-j2', 'mkfs.btrfs', 'btrfs'], cwd=source, check=True)
        (prefix / 'bin').mkdir(parents=True, exist_ok=True)
        for name in ('mkfs.btrfs', 'btrfs'):
            shutil.copy2(source / name, prefix / 'bin' / name)
    return prefix / 'bin'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mtools', action='store_true')
    args = parser.parse_args()
    print(mtools() if args.mtools else fetch())
