#!/usr/bin/env python3
"""Cross-build the ARM64 Go bootstrap from sources with the existing host Go."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request

PROJECT = Path(__file__).resolve().parents[1]
VERSION = '1.27.3'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rootfs', type=Path, required=True)
    args = parser.parse_args()
    if os.geteuid() != 0:
        subprocess.run(['unshare', '--user', '--map-auto', '--map-root-user', sys.executable,
                        str(Path(__file__).resolve()), *sys.argv[1:]], check=True)
        return
    root = args.rootfs.resolve()
    if not root.is_relative_to(PROJECT / 'build'):
        raise ValueError('Use a prepared build rootfs below the project build directory')
    archive_name = 'go' + VERSION + '.src.tar.gz'
    manifest = (root / 'var/db/repos/gentoo/dev-lang/go/Manifest').read_text()
    match = re.search(r'^DIST ' + re.escape(archive_name) + r' (\d+) .* SHA512 ([0-9a-f]+)$', manifest, re.M)
    if not match:
        raise ValueError('The prepared Gentoo tree lacks the pinned Go source')
    go = shutil.which('go')
    if not go:
        raise ValueError('Install a source-built host Go >=1.24.6 before preparing the ARM64 bootstrap')
    host = subprocess.check_output([go, 'env', '-json', 'GOROOT', 'GOVERSION'], text=True)
    seed = json.loads(host)
    version = re.search(r'go(\d+)\.(\d+)\.(\d+)', seed['GOVERSION'])
    if not version or tuple(map(int, version.groups())) < (1, 24, 6):
        raise ValueError('The source bootstrap requires host Go >=1.24.6')
    work = PROJECT / 'build/gentoo-go-bootstrap'
    work.mkdir(parents=True, exist_ok=True)
    lock = (work / 'build.lock').open('a')
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
    archive = work / archive_name
    if not archive.exists():
        temporary = archive.with_suffix('.part')
        with urllib.request.urlopen('https://go.dev/dl/' + archive_name, timeout=60) as stream, temporary.open('wb') as output:
            shutil.copyfileobj(stream, output, 1024 * 1024)
        temporary.replace(archive)
    if archive.stat().st_size != int(match[1]) or hashlib.sha512(archive.read_bytes()).hexdigest() != match[2]:
        raise ValueError('Go source checksum mismatch')
    source = work / 'go'
    if not source.exists():
        with tarfile.open(archive) as stream:
            stream.extractall(work, filter='data')
    proof = {'go_version': VERSION, 'source_sha512': match[2], 'host_seed': seed['GOVERSION'],
             'target': 'linux/arm64', 'flags': ['-trimpath'], 'downloaded_bootstrap_binary': False}
    stamp = work / 'built.json'
    if not stamp.exists() or json.loads(stamp.read_text()) != proof:
        env = dict(os.environ, GOOS='linux', GOARCH='arm64', CGO_ENABLED='0', GOENV='off',
                   GOFLAGS='-trimpath', GOEXPERIMENT='', GOTOOLCHAIN='local', GOROOT_BOOTSTRAP=seed['GOROOT'],
                   GOMAXPROCS=str(len(os.sched_getaffinity(0))))
        env.pop('GOROOT', None)
        subprocess.run(['bash', 'make.bash'], cwd=source / 'src', env=env, check=True)
        stamp.write_text(json.dumps(proof, indent=2) + '\n')
    stage = work / 'package/rootfs'
    destination = stage / 'usr/lib/go-bootstrap'
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    for name in ('src', 'api', 'pkg/include', 'lib'):
        if (source / name).is_dir():
            shutil.copytree(source / name, destination / name,
                            ignore=shutil.ignore_patterns('testdata', '*.syso'))
    for name in ('VERSION', 'go.env'):
        shutil.copy2(source / name, destination / name)
    (destination / 'bin').mkdir()
    shutil.copy2(source / 'bin/linux_arm64/go', destination / 'bin/go')
    shutil.copytree(source / 'pkg/tool/linux_arm64', destination / 'pkg/tool/linux_arm64')
    for path in destination.rglob('*'):
        if not path.is_file():
            continue
        with path.open('rb') as stream:
            header = stream.read(20)
        if header[:4] == b'\x7fELF' and header[18:20] != b'\xb7\x00':
            raise ValueError('Non-ARM64 ELF in the Go bootstrap: ' + str(path))
    output = PROJECT / 'output/gentoo-go-bootstrap'
    output.mkdir(parents=True, exist_ok=True)
    package = output / ('go-bootstrap-' + VERSION + '-source-built-arm64.tar.xz')
    def metadata(info):
        info.uid = info.gid = 0
        info.uname = info.gname = 'root'
        info.mtime = 0
        return info
    with tarfile.open(package, 'w:xz', preset=3) as stream:
        stream.add(stage, arcname='rootfs', filter=metadata)
    (output / 'build.json').write_text(json.dumps(proof, indent=2) + '\n')
    overlay = root / 'var/db/repos/vermeer-bootstrap'
    (overlay / 'profiles').mkdir(parents=True, exist_ok=True)
    (overlay / 'profiles/repo_name').write_text('vermeer-bootstrap\n')
    (overlay / 'metadata').mkdir(exist_ok=True)
    (overlay / 'metadata/layout.conf').write_text('masters = gentoo\nthin-manifests = true\n')
    ebuild = overlay / 'dev-lang/go-bootstrap'
    ebuild.mkdir(parents=True, exist_ok=True)
    (ebuild / ('go-bootstrap-' + VERSION + '.ebuild')).write_text(f'''EAPI=8
DESCRIPTION="ARM64 Go bootstrap built locally from verified upstream source"
HOMEPAGE="https://go.dev"
SRC_URI="{package.name}"
LICENSE="BSD"
SLOT="0"
KEYWORDS="arm64"
RESTRICT="fetch strip"
QA_FLAGS_IGNORED="usr/lib/go-bootstrap/.*"
S="${{WORKDIR}}"
pkg_nofetch() {{ einfo "Run scripts/prepare-go-bootstrap.py on the source build host."; }}
src_install() {{ cp -a rootfs/. "${{ED}}/" || die; }}
''')
    data = package.read_bytes()
    (ebuild / 'Manifest').write_text('DIST ' + package.name + ' ' + str(len(data)) +
        ' BLAKE2B ' + hashlib.blake2b(data).hexdigest() + ' SHA512 ' + hashlib.sha512(data).hexdigest() + '\n')
    shutil.copy2(package, root / 'var/cache/distfiles' / package.name)
    repo = root / 'etc/portage/repos.conf/vermeer-bootstrap.conf'
    repo.parent.mkdir(parents=True, exist_ok=True)
    repo.write_text('[vermeer-bootstrap]\nlocation = /var/db/repos/vermeer-bootstrap\nmasters = gentoo\nauto-sync = no\npriority = 100\n')
    print('Source-built Go bootstrap ready:', package, flush=True)


if __name__ == '__main__':
    main()
