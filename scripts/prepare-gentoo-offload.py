#!/usr/bin/env python3
"""Build a matching x86_64 compiler backend for this pinned Gentoo ARM64 stage."""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import socket
import subprocess
import sys
import tarfile
import urllib.request
from compiler_offload import PROJECT, TOOLS, digest, validate

TRIPLE = 'aarch64-unknown-linux-gnu'
COMPILERS = ('gcc', 'g++', 'cc', 'c++', 'gcc-16', 'g++-16',
             TRIPLE + '-gcc', TRIPLE + '-g++', 'aarch64-linux-gnu-gcc', 'aarch64-linux-gnu-g++')


def run(argv, **kwargs):
    print('+', shlex.join(str(x) for x in argv), flush=True)
    return subprocess.run([str(x) for x in argv], check=True, **kwargs)


def fetch_source(lock, key, work, folder):
    item = lock[key]
    archive = work / item['url'].rsplit('/', 1)[1]
    work.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        temporary = archive.with_suffix('.part')
        with urllib.request.urlopen(item['url'], timeout=60) as stream, temporary.open('wb') as output:
            shutil.copyfileobj(stream, output, 1024 * 1024)
        temporary.replace(archive)
    import hashlib
    if archive.stat().st_size != item['size'] or hashlib.sha512(archive.read_bytes()).hexdigest() != item['sha512']:
        raise ValueError('Pinned source checksum mismatch: ' + archive.name)
    destination = work / folder
    if not destination.exists():
        temporary = work / (folder + '.extracting')
        if temporary.exists():
            shutil.rmtree(temporary)
        temporary.mkdir()
        with tarfile.open(archive) as source:
            source.extractall(temporary, filter='data')
        temporary.replace(destination)
    return destination


def patch_sources(source, patches, marker):
    if not (source / marker).exists():
        for path in patches:
            with path.open('rb') as stream:
                run(['patch', '--batch', '--forward', '-p1'], cwd=source, stdin=stream)
        (source / marker).write_text('Pinned Gentoo compiler offload patches\n')


def make(source, build, options, targets, jobs, env):
    identity = {'configure': [str(source / 'configure'), *options],
                'environment': {key: env.get(key) for key in ('CC', 'CXX', 'CFLAGS', 'CXXFLAGS', 'CPPFLAGS', 'LDFLAGS', 'AR', 'RANLIB', 'PATH')}}
    stamp = build / '.offload-config.json'
    if stamp.exists() and json.loads(stamp.read_text()) != identity:
        if not build.resolve().is_relative_to(TOOLS.resolve()):
            raise ValueError('Compiler build directory escapes host-tools')
        shutil.rmtree(build)
    build.mkdir(parents=True, exist_ok=True)
    if not stamp.exists() or not (build / 'Makefile').exists():
        run([source / 'configure', *options], cwd=build, env=env)
        stamp.write_text(json.dumps(identity, indent=2) + '\n')
    run(['make', '-j' + str(jobs), *targets], cwd=build, env=env)


def aliases():
    work = TOOLS / 'distcc-offload'
    for directory in (work / 'client', work / 'server-bin', work / 'host/lib/distcc'):
        directory.mkdir(parents=True, exist_ok=True)
        for name in COMPILERS:
            compiler = 'g++' if '++' in name else 'gcc'
            target = 'distcc' if directory.name == 'client' else str(TOOLS / ('gcc-offload/install/bin/' + TRIPLE + '-' + compiler))
            path = directory / name
            if path.is_symlink() and os.readlink(path) == target:
                continue
            if path.exists() or path.is_symlink():
                raise ValueError('Unexpected compiler alias: ' + str(path))
            path.symlink_to(target)


def build(root, jobs):
    if platform.machine() != 'x86_64':
        raise ValueError('This optional compiler backend currently supports an x86_64 build host')
    configargs = root / ('usr/lib/gcc/' + TRIPLE + '/16/plugin/include/configargs.h')
    if 'Gentoo 16.2.1_p20260926 p1' not in configargs.read_text():
        raise ValueError('This backend is pinned to Gentoo GCC 16.2.1_p20260926 p1; update the source pins first')
    if not any((root / 'var/db/pkg/sys-libs').glob('glibc-2.43*')) or not (root / 'var/db/pkg/sys-devel/binutils-2.47').is_dir():
        raise ValueError('The pinned backend requires target glibc 2.43 and binutils 2.47')
    lock = json.loads((PROJECT / 'host-tools.lock').read_text())
    repo = root / 'var/db/repos/gentoo'
    import hashlib
    for relative, expected in lock['offload-gentoo-aux'].items():
        if hashlib.sha512((repo / relative).read_bytes()).hexdigest() != expected:
            raise ValueError('Pinned Gentoo patch changed: ' + relative)
    host_env = dict(os.environ, CC='/usr/bin/gcc', CXX='/usr/bin/g++', CFLAGS='-O2 -pipe', CXXFLAGS='-O2 -pipe')
    binutils = TOOLS / 'binutils-offload'
    source = fetch_source(lock, 'binutils-offload-source', binutils, 'source') / 'binutils-2.47'
    patches = fetch_source(lock, 'binutils-offload-patches', binutils, 'patches')
    patch_sources(source, sorted(patches.rglob('*.patch')), '.vermeer-patched')
    prefix = binutils / 'install'
    make(source, binutils / 'build', ['--prefix=' + str(prefix), '--target=' + TRIPLE,
        '--disable-gdb', '--disable-gdbserver', '--disable-gprofng', '--disable-nls', '--disable-werror',
        '--with-zstd', '--enable-plugins', '--with-pkgversion=Gentoo 2.47 p1'],
        ['all-gas', 'all-ld', 'all-binutils'], jobs, host_env)
    run(['make', 'install-gas', 'install-ld', 'install-binutils'], cwd=binutils / 'build', env=host_env)

    gcc = TOOLS / 'gcc-offload'
    source = fetch_source(lock, 'gcc-offload-source', gcc, 'source') / 'gcc-16-20260926'
    patches = fetch_source(lock, 'gcc-offload-patches', gcc, 'patches')
    patch_sources(source, [*sorted((patches / 'patch').glob('*.patch')),
        repo / 'sys-devel/gcc/files/gcc-13-fix-cross-fixincludes.patch'], '.vermeer-patches-applied')
    prefix = gcc / 'install'
    gcc_env = dict(host_env, PATH=str(binutils / 'install/bin') + ':/usr/bin:/bin',
        CFLAGS='-O2 -pipe -DDEF_GENTOO_SCP -DDEF_GENTOO_ZNOW',
        CXXFLAGS='-O2 -pipe -DDEF_GENTOO_SCP -DDEF_GENTOO_ZNOW')
    make(source, gcc / 'build-matched', ['--prefix=' + str(prefix), '--target=' + TRIPLE,
        '--enable-languages=c,c++', '--disable-bootstrap', '--disable-multilib', '--without-headers',
        '--with-glibc-version=2.43', '--disable-nls', '--enable-checking=release',
        '--with-pkgversion=Gentoo 16.2.1_p20260926 p1', '--with-bugurl=https://bugs.gentoo.org/',
        '--with-system-zlib', '--with-zstd', '--without-isl', '--enable-lto', '--enable-threads=posix',
        '--enable-__cxa_atexit', '--enable-clocale=gnu', '--enable-default-pie', '--enable-default-ssp',
        '--disable-fixincludes', '--disable-libsanitizer', '--disable-libquadmath', '--disable-libgomp',
        '--disable-libatomic', '--disable-libssp', '--disable-libstdcxx-pch', '--disable-werror',
        '--with-as=' + str(binutils / ('install/bin/' + TRIPLE + '-as')),
        '--with-ld=' + str(binutils / ('install/bin/' + TRIPLE + '-ld')), '--disable-standard-branch-protection'],
        ['all-gcc'], jobs, gcc_env)
    run(['make', 'install-gcc'], cwd=gcc / 'build-matched', env=gcc_env)

    distcc = TOOLS / 'distcc-offload'
    source = fetch_source(lock, 'distcc-offload-source', distcc, 'source') / 'distcc-3.4'
    patch_sources(source, [repo / relative for relative in lock['offload-gentoo-aux']
                          if relative.startswith('sys-devel/distcc/')], '.gentoo-patches')
    run(['autoreconf', '-fi'], cwd=source)
    options = ['--disable-pump-mode', '--disable-Werror', '--without-auth', '--without-avahi',
               '--without-gtk', '--without-gnome', '--with-included-popt']
    env = dict(host_env, CPPFLAGS='-DPY_SSIZE_T_CLEAN')
    make(source, distcc / 'host-build', ['--prefix=' + str(distcc / 'host'), '--without-libiberty', *options],
         ['PYTHON=', 'distccd'], jobs, env)
    (distcc / 'host/bin').mkdir(parents=True, exist_ok=True)
    shutil.copy2(distcc / 'host-build/distccd', distcc / 'host/bin/distccd')

    compiler = gcc / ('install/bin/' + TRIPLE + '-gcc')
    include = subprocess.check_output([str(compiler), '-print-file-name=include'], text=True).strip()
    compiler_args = [str(compiler), '--sysroot=' + str(root), '-B' + str(root / ('usr/lib/gcc/' + TRIPLE + '/16/')),
                     '-L' + str(root / 'usr/lib64')]
    cpp = shlex.join(['-nostdinc', '-isystem', include, '-isystem', str(root / 'usr/include')])
    env = dict(host_env, CC=shlex.join(compiler_args), CFLAGS='-O2 -pipe -fPIC -std=gnu17', CPPFLAGS=cpp,
               AR=str(binutils / ('install/bin/' + TRIPLE + '-ar')),
               RANLIB=str(binutils / ('install/bin/' + TRIPLE + '-ranlib')))
    binutils_source = binutils / 'source/binutils-2.47'
    make(binutils_source / 'libiberty', distcc / 'arm-libiberty',
        ['--host=' + TRIPLE, '--build=x86_64-pc-linux-gnu', '--disable-multilib'], [], jobs, env)
    env.update(CPPFLAGS=cpp + ' -DPY_SSIZE_T_CLEAN -I' + shlex.quote(str(binutils_source / 'include')),
               LDFLAGS='-L' + shlex.quote(str(distcc / 'arm-libiberty')))
    make(source, distcc / 'arm-build', ['--host=' + TRIPLE, '--build=x86_64-pc-linux-gnu', '--prefix=/usr', *options],
         ['PYTHON=', 'distcc'], jobs, env)
    (distcc / 'client').mkdir(exist_ok=True)
    shutil.copy2(distcc / 'arm-build/distcc', distcc / 'client/distcc')
    aliases()


def validate_target(config):
    spec = importlib.util.spec_from_file_location('gentoo', PROJECT / 'scripts/gentoo-rootfs.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    os.environ.pop('VERMEER_DISTCC', None)
    gentoo = module.Gentoo(config)
    module.namespace_setup(gentoo.work)
    client = TOOLS / 'distcc-offload/client/distcc'
    header = client.read_bytes()[:20]
    if header[:6] != b'\x7fELF\x02\x01' or header[18:20] != b'\xb7\x00':
        raise ValueError('The distcc client is not an ARM64 ELF executable')
    gentoo.chroot(['/opt/vermeer-build-rootfs-files/build/host-tools/distcc-offload/client/distcc', '--version'])
    work = TOOLS / 'compiler-preflight'
    work.mkdir(exist_ok=True)
    base = '/opt/vermeer-build-rootfs-files/build/host-tools/compiler-preflight/'
    flags = shlex.split(config['common_flags'])
    sources = {
        'c': '#include <stdint.h>\n#include <stdatomic.h>\nstatic _Atomic uint64_t n;\nint main(void) { atomic_fetch_add(&n, 41); return n != 41; }\n',
        'cpp': '#include <string>\n#include <atomic>\nthread_local std::string s="vermeer";\nstd::atomic<int> n{7};\nint main() { try { if(s.size()!=7) throw 1; } catch(...) { return 1; } return n.load()!=7; }\n',
    }
    for language, compiler, suffix, kind in [('c', 'gcc', 'c', 'cpp-output'), ('cpp', 'g++', 'cpp', 'c++-cpp-output')]:
        source = 'probe.' + suffix
        (work / source).write_text(sources[language])
        preprocessed = source + ('.i' if language == 'c' else '.ii')
        cross = TOOLS / ('gcc-offload/install/bin/' + TRIPLE + '-' + compiler)
        gentoo.chroot([compiler, *flags, '-E', base + source, '-o', base + preprocessed])
        with (work / (language + '-macros')).open('w') as stream:
            gentoo.chroot([compiler, *flags, '-nostdinc', '-dM', '-E', '-x', 'c' if language == 'c' else 'c++', '/dev/null'], stdout=stream)
        macros = subprocess.check_output([str(cross), *flags, '-nostdinc', '-dM', '-E', '-x',
                                          'c' if language == 'c' else 'c++', '/dev/null'], text=True)
        if sorted(macros.splitlines()) != sorted((work / (language + '-macros')).read_text().splitlines()):
            raise ValueError('Target and offload compiler predefined macros differ: ' + language)
        compile_flags = [*flags, '-fpreprocessed', '-x', kind, '-c']
        native = language + '-native.o'
        remote = language + '-offload.o'
        gentoo.chroot([compiler, *compile_flags, base + preprocessed, '-o', base + native])
        run([cross, *compile_flags, work / preprocessed, '-o', work / remote])
        if (work / native).read_bytes() != (work / remote).read_bytes():
            raise ValueError('Target and offload compiler objects differ: ' + language)
        for obj in (native, remote):
            gentoo.chroot([compiler, base + obj, '-o', base + obj + '.exe'])
            gentoo.chroot([base + obj + '.exe'])
    target = ['usr/lib/gcc/' + TRIPLE + '/16/plugin/include/' + name for name in ('configargs.h', 'auto-host.h')]
    binaries = ['gcc-offload/install/bin/' + TRIPLE + '-' + cc for cc in ('gcc', 'g++')]
    binaries += ['gcc-offload/install/libexec/gcc/' + TRIPLE + '/16.2.1/' + cc for cc in ('cc1', 'cc1plus')]
    binaries += ['binutils-offload/install/bin/' + TRIPLE + '-as', 'distcc-offload/client/distcc', 'distcc-offload/host/bin/distccd']
    manifest = {'format': 1, 'target': {name: digest(gentoo.root / name) for name in target},
                'tools': {name: digest(TOOLS / name) for name in binaries},
                'aliases': {str(path.relative_to(TOOLS)): os.readlink(path)
                            for directory in ('client', 'server-bin', 'host/lib/distcc')
                            for path in (TOOLS / 'distcc-offload' / directory).iterdir() if path.is_symlink()},
                'validation': {'compiler_builtins': 'identical', 'c_and_cpp_objects': 'byte-identical', 'target_runtime': 'passed'}}
    destination = TOOLS / 'distcc-offload/manifest.json'
    temporary = destination.with_suffix('.new')
    temporary.write_text(json.dumps(manifest, indent=2) + '\n')
    temporary.replace(destination)
    print('Matching C/C++ compiler backend verified; links and target programs remain ARM64.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    local = PROJECT / 'config.gentoo-image.local.json'
    parser.add_argument('--config', type=Path, default=local if local.exists() else PROJECT / 'gentoo-image.example.json')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--verify', action='store_true', help='Check the installed helper fingerprints without rebuilding')
    parser.add_argument('--inside-namespace', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work = (PROJECT / config['work_dir']).resolve()
    if work == PROJECT or not work.is_relative_to(PROJECT) or not 1 <= args.jobs <= 256:
        raise ValueError('Invalid work directory or job count')
    root = work / 'root-tree/@'
    if args.verify:
        validate(root)
        print('Compiler helper and target fingerprints match.')
        return
    if args.inside_namespace:
        validate_target(config)
        return
    TOOLS.mkdir(parents=True, exist_ok=True)
    with (work / 'build.lock').open('a') as root_lock, (TOOLS / 'compiler-offload.lock').open('a') as lock:
        fcntl.flock(root_lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with socket.socket() as check:
            check.bind(('127.0.0.1', 3633))
        build(root, args.jobs)
        command = ['unshare', '--mount', '--pid', '--uts', '--ipc', '--fork', '--kill-child', '--propagation', 'private', '--user']
        command += ['--map-auto', '--map-root-user'] if os.geteuid() else ['--map-users=0:0:65536', '--map-groups=0:0:65536']
        run([*command, sys.executable, Path(__file__).resolve(), '--config', args.config.resolve(), '--inside-namespace'])


if __name__ == '__main__':
    main()
