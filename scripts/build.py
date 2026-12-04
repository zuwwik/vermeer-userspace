#!/usr/bin/env python3
"""Build pinned ARM64 BSP components into a separate rootfs tree."""
import argparse
import hashlib
import io
import json
import os
import platform
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from recipes import RECIPES, build_component


def run(argv, **kw):
    print('+', ' '.join(str(x) for x in argv), flush=True)
    return subprocess.run([str(x) for x in argv], check=True, **kw)


def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args], text=True).strip()


def file_record(path, root):
    record = {'path': str(path.relative_to(root)), 'mode': path.lstat().st_mode & 0o777}
    if path.is_symlink():
        record['symlink'] = os.readlink(path)
    else:
        record['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    return record


def archive_metadata(info):
    info.uid = info.gid = 0
    info.uname = info.gname = 'root'
    info.mtime = int(os.environ.get('SOURCE_DATE_EPOCH', '0'))
    return info


class Build:
    def __init__(self, config):
        self.c = config
        def absolute(name):
            path = Path(config[name]).expanduser()
            return (ROOT / path).resolve() if not path.is_absolute() else path.resolve()
        self.work, self.output, self.sources = (absolute(k) for k in ('build_dir', 'output', 'source_dir'))
        for path in (self.work, self.output, self.sources):
            if path == Path('/') or path == ROOT or not path.is_relative_to(ROOT):
                raise ValueError('Build/output/source directories must be below the project directory')
        self.stage = self.output / 'rootfs'
        self.sdk = self.work / 'sysroot'
        self.libdir = config['libdir']
        if self.libdir not in ('lib', 'lib64') or config['arch'] != 'aarch64':
            raise ValueError('Expected aarch64 and lib or lib64')
        self.prefix = config['cross_compile']
        self.cc, self.cxx = self.prefix + 'gcc', self.prefix + 'g++'
        self.jobs = str(int(config['jobs']))
        self.lock = json.loads((ROOT / 'sources.lock').read_text())
        self.env = dict(os.environ)

    def prepare(self):
        source = Path(self.c['sysroot']).expanduser().resolve(strict=True)
        if source == Path('/') or not (source / 'usr/include').exists():
            raise ValueError('Use a dedicated ARM64 sysroot containing usr/include, never the host root')
        marker = self.work / 'sdk-input.json'
        identity = {'sysroot': str(source), 'libc': self.c['libc'], 'compiler': self.cc}
        if marker.exists() and json.loads(marker.read_text()) != identity:
            raise ValueError('Build directory belongs to another SDK; use a new build_dir')
        self.work.mkdir(parents=True, exist_ok=True)
        if not self.sdk.exists():
            self.sdk.mkdir()
            run(['cp', '-a', '--reflink=auto', str(source) + '/.', self.sdk])
            marker.write_text(json.dumps(identity))
        probe = self.work / 'abi.c'
        probe.write_text('int main(void) { return 0; }\n')
        self.flags = ['--sysroot=' + str(self.sdk), *shlex.split(self.c.get('common_flags', '-O2'))]
        runtime_dirs = sorted(path for path in (self.sdk / 'usr/lib/gcc').glob('*/*')
                              if (path / 'libgomp.so.1').exists())
        self.link_flags = [*self.flags, *('-Wl,-rpath-link=' + str(path) for path in runtime_dirs)]
        run([self.cc, *self.flags, probe, '-o', self.work / 'abi'])
        elf = subprocess.check_output([self.prefix + 'readelf', '-h', '-l', str(self.work / 'abi')], text=True)
        expected = 'ld-musl-aarch64.so.1' if self.c['libc'] == 'musl' else 'ld-linux-aarch64.so.1'
        if 'AArch64' not in elf or expected not in elf:
            raise ValueError('Compiler/sysroot does not match requested ARM64 libc')
        if self.stage.exists() and any(self.stage.iterdir()) and not getattr(self, 'resuming', False):
            raise ValueError('Output already populated; select a new output/build directory')
        self.stage.mkdir(parents=True, exist_ok=True)
        # pkg-config sees only the target SDK. Built components are merged into it.
        self.env.update(CC=self.cc, CXX=self.cxx, AR=self.prefix + 'ar',
                        CFLAGS=shlex.join(self.flags), CXXFLAGS=shlex.join(self.flags),
                        LDFLAGS=shlex.join(self.link_flags), PKG_CONFIG_SYSROOT_DIR=str(self.sdk),
                        PKG_CONFIG_PATH='', PKG_CONFIG_LIBDIR=':'.join(str(self.sdk / x) for x in
                        (f'usr/{self.libdir}/pkgconfig', 'usr/lib/pkgconfig', 'usr/share/pkgconfig',
                         'usr/local/lib/pkgconfig')))
        self.env['GIT_CEILING_DIRECTORIES'] = str(self.work / 'source')
        self.cross = self.work / 'meson.ini'
        self.cross.write_text("[binaries]\nc = '" + self.cc + "'\ncpp = '" + self.cxx +
            "'\nar = '" + self.prefix + "ar'\nstrip = '" + self.prefix + "strip'\npkg-config = 'pkg-config'\n" +
            "[host_machine]\nsystem = 'linux'\ncpu_family = 'aarch64'\ncpu = 'aarch64'\nendian = 'little'\n" +
            "[properties]\nneeds_exe_wrapper = " + str(platform.machine() != 'aarch64').lower() +
            "\nsys_root = '" + str(self.sdk) + "'\n" +
            "pkg_config_libdir = " + repr(self.env['PKG_CONFIG_LIBDIR'].split(':')) + "\n" +
            "[built-in options]\nc_args = " + repr(self.flags) + "\ncpp_args = " + repr(self.flags) +
            "\nc_link_args = " + repr(self.link_flags) + "\ncpp_link_args = " + repr(self.link_flags) + '\n')
        self.cmake = self.work / 'toolchain.cmake'
        self.cmake.write_text(f'''set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_C_COMPILER {self.cc})
set(CMAKE_CXX_COMPILER {self.cxx})
set(CMAKE_SYSROOT "{self.sdk}")
set(CMAKE_FIND_ROOT_PATH "{self.sdk}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
''')

    def source(self, name):
        item = self.lock[name]
        dest = self.sources / name
        if not dest.exists():
            dest.mkdir(parents=True)
            run(['git', '-C', dest, 'init', '-q'])
            run(['git', '-C', dest, 'remote', 'add', 'origin', item['url']])
        revision = item['revision']
        try:
            git(dest, 'cat-file', '-e', revision + '^{commit}')
        except subprocess.CalledProcessError:
            run(['git', '-C', dest, 'fetch', '--depth=1', 'origin', revision])
        # Export a clean tree; never reset or edit the user's source checkout.
        tree = self.work / 'source' / name
        stamp = tree.parent / (name + '.lock.json')
        identity = dict(item)
        if item.get('patch'):
            identity['patch_sha256'] = hashlib.sha256((ROOT / item['patch']).read_bytes()).hexdigest()
        if tree.exists():
            if not stamp.exists() or json.loads(stamp.read_text()) != identity:
                raise ValueError('Source snapshot incomplete or pin changed; select a new build_dir: ' + name)
            return tree
        tree.mkdir(parents=True)
        archive = self.work / (name + '.tar')
        run(['git', '-C', dest, 'archive', '--format=tar', '-o', archive, revision])
        with tarfile.open(archive) as tar:
            tar.extractall(tree, filter='data')
        archive.unlink()
        if item.get('patch'):
            with (ROOT / item['patch']).open('rb') as patch:
                run(['patch', '-p1', '--batch', '--forward'], cwd=tree, stdin=patch)
        stamp.write_text(json.dumps(identity, indent=2))
        return tree

    def meson(self, name, source, options=(), prefix='/usr'):
        dest = self.work / name
        environment = dict(self.env)
        # Meson must resolve native build tools against the host. The cross
        # file supplies the target pkg-config directories independently.
        for key in ('PKG_CONFIG_SYSROOT_DIR', 'PKG_CONFIG_LIBDIR'):
            environment.pop(key, None)
        if (dest / 'meson-private/coredata.dat').exists():
            options = [*options, '--reconfigure']
        run(['meson', 'setup', dest, source, '--cross-file', self.cross, '--prefix=' + prefix,
             '--libdir=' + self.libdir, '--sysconfdir=/etc', '--buildtype=release',
             '--wrap-mode=nofallback', *options], env=environment)
        run(['meson', 'compile', '-C', dest, '-j', self.jobs], env=environment)
        run(['meson', 'install', '-C', dest, '--no-rebuild'],
            env={**environment, 'DESTDIR': str(self.stage)})
        self.relocate_sdk_data()
        return dest

    def relocate_sdk_data(self):
        directory = self.stage / str(self.sdk).lstrip('/')
        if not directory.is_dir():
            return
        allowed = ('usr/lib/systemd/', 'usr/lib/udev/', 'usr/share/polkit-1/')
        for source in directory.rglob('*'):
            if not source.is_file():
                continue
            relative = source.relative_to(directory)
            if not str(relative).startswith(allowed):
                raise ValueError('Unexpected SDK path in installed payload: ' + str(relative))
            destination = self.stage / relative
            if destination.exists() and destination.read_bytes() != source.read_bytes():
                raise ValueError('Conflicting installed SDK data: ' + str(relative))
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        shutil.rmtree(directory)

    def put(self, source, target, mode=None):
        dest = self.stage / target.lstrip('/')
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        if mode is not None:
            dest.chmod(mode)

    def write(self, target, text, mode=0o644):
        dest = self.stage / target.lstrip('/')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text)
        dest.chmod(mode)

    def merge_sdk(self):
        # Development outputs only. Firmware, Android overlays, units and user
        # state are not dependencies of the next native library compilation.
        for name in ('usr/include', 'usr/lib', 'usr/lib64', 'usr/local/include',
                     'usr/local/lib', 'usr/share/pkgconfig'):
            source = self.stage / name
            if source.is_dir():
                destination = self.sdk / name
                destination.mkdir(parents=True, exist_ok=True)
                run(['cp', '-a', '--reflink=auto', str(source) + '/.', destination])


def selected_components(requested):
    selected = []
    def add(name):
        if name not in RECIPES:
            raise ValueError('Unknown component: ' + name)
        for dep in RECIPES[name]['depends']:
            add(dep)
        if name not in selected:
            selected.append(name)
    for name in requested:
        add(name)
    return selected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, default=ROOT / 'config.json')
    p.add_argument('--components', help='Comma-separated component names')
    p.add_argument('--list', action='store_true')
    p.add_argument('--plan', action='store_true', help='Print resolved plan; no fetching or building')
    p.add_argument('--arch', choices=['aarch64'])
    p.add_argument('--distro', choices=['gentoo', 'alpine', 'postmarketos', 'arch', 'void', 'debian', 'custom'])
    p.add_argument('--libc', choices=['glibc', 'musl'])
    p.add_argument('--init', choices=['systemd', 'openrc', 'runit', 'none'])
    p.add_argument('--sysroot')
    p.add_argument('--cross-compile')
    p.add_argument('--jobs', type=int)
    p.add_argument('--rebuild', action='store_true', help='Remove this configuration build/output directories and rebuild')
    a = p.parse_args()
    if a.list:
        print(json.dumps(RECIPES, indent=2)); return
    if not a.config.exists():
        p.error('Run configure.sh or copy config.example.json to config.json')
    c = json.loads(a.config.read_text())
    old_variant = (c['libc'], c['init'])
    for key in ('arch', 'distro', 'libc', 'init', 'sysroot', 'cross_compile', 'jobs'):
        if getattr(a, key) is not None:
            c[key] = getattr(a, key)
    if old_variant != (c['libc'], c['init']):
        c['build_dir'] = f"build/{c['libc']}-{c['init']}"
        c['output'] = f"output/{c['libc']}-{c['init']}"
    if int(c['jobs']) < 1:
        p.error('jobs must be positive')
    requested = a.components.split(',') if a.components else c['components']
    if requested == ['all']:
        requested = json.loads((ROOT / 'config.example.json').read_text())['components']
    selected = selected_components(requested)
    if a.plan:
        print(json.dumps({'config': c, 'order': selected, 'recipes': {n: RECIPES[n] for n in selected}}, indent=2)); return
    b = Build(c)
    signature = hashlib.sha256(json.dumps({'config': c, 'components': selected, 'sources': b.lock,
        'scripts': {str(x.relative_to(ROOT)): hashlib.sha256(x.read_bytes()).hexdigest()
                    for x in sorted((ROOT / 'scripts').glob('*.py'))},
        'patches': {x.name: hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted((ROOT / 'patches').glob('*.patch'))}},
        sort_keys=True).encode()).hexdigest()
    if a.rebuild:
        for path in (b.work, b.output):
            if path.exists():
                shutil.rmtree(path)
    elif (b.output / 'manifest.json').exists():
        previous = json.loads((b.output / 'manifest.json').read_text())
        if previous.get('build_signature') == signature:
            import importlib.util
            spec = importlib.util.spec_from_file_location('check_tree', ROOT / 'scripts/check-tree.py')
            checker = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(checker)
            checker.check(b.output)
            print('Up to date:', b.output)
            return
        p.error('Output belongs to another build; choose a new configuration or --rebuild')
    progress = b.output / 'progress.json'
    restored = []
    if progress.exists():
        saved = json.loads(progress.read_text())
        if saved['build_signature'] != signature:
            p.error('Partial build has different options or sources; use a new directory or --rebuild')
        restored = saved['completed']
        b.resuming = True
        if b.stage.exists():
            shutil.rmtree(b.stage)
        if b.sdk.exists():
            shutil.rmtree(b.sdk)
        for item in restored:
            archive = b.output / 'packages' / (item['name'] + '.tar.xz')
            if hashlib.sha256(archive.read_bytes()).hexdigest() != item['sha256']:
                raise ValueError('Damaged component checkpoint: ' + item['name'])
            with tarfile.open(archive) as tar:
                members = [m for m in tar.getmembers() if m.name.startswith('rootfs/')]
                tar.extractall(b.output, members=members, filter='data')
    b.prepare()
    completed = [item['name'] for item in restored]
    packages = b.output / 'packages'
    packages.mkdir(exist_ok=True)
    ownership = {}
    if restored:
        for item in restored:
            with tarfile.open(packages / (item['name'] + '.tar.xz')) as tar:
                metadata = json.load(tar.extractfile('manifest.json'))
            for record in metadata['files']:
                ownership[record['path']] = item['name']
        b.merge_sdk()
    progress.write_text(json.dumps({'build_signature': signature, 'completed': restored}, indent=2) + '\n')
    for name in selected:
        if name in completed:
            print('Restored component checkpoint:', name)
            continue
        before = {x['path']: x for x in (file_record(p, b.stage) for p in b.stage.rglob('*')
                  if p.is_file() or p.is_symlink())}
        build_component(b, name)
        source = b.source(RECIPES[name]['source'])
        license_dir = b.stage / 'usr/share/doc/vermeer-bsp/licenses' / name
        license_dir.mkdir(parents=True, exist_ok=True)
        for path in source.iterdir():
            if path.is_file() and path.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE')):
                shutil.copy2(path, license_dir / path.name)
            elif path.is_dir() and path.name == 'LICENSES':
                shutil.copytree(path, license_dir / path.name, dirs_exist_ok=True)
        after = [file_record(p, b.stage) for p in sorted(b.stage.rglob('*')) if p.is_file() or p.is_symlink()]
        delta = [item for item in after if before.get(item['path']) != item]
        for item in delta:
            ownership[item['path']] = name
        metadata = {'schema': 1, 'arch': 'aarch64', 'libc': c['libc'], 'init': c['init'],
                    'libdir': b.libdir, 'distro': c['distro'], 'components': [name],
                    'sources': b.lock, 'files': delta, 'hardware_validation': 'NOT_TESTED_ON_GENTOO'}
        with tarfile.open(packages / (name + '.tar.xz'), 'w:xz') as tar:
            for item in delta:
                tar.add(b.stage / item['path'], arcname='rootfs/' + item['path'], recursive=False, filter=archive_metadata)
            contents = (json.dumps(metadata, indent=2) + '\n').encode()
            header = tarfile.TarInfo('manifest.json')
            header.size = len(contents)
            tar.addfile(header, io.BytesIO(contents))
        b.merge_sdk()
        completed.append(name)
        restored.append({'name': name, 'sha256': hashlib.sha256((packages / (name + '.tar.xz')).read_bytes()).hexdigest()})
        temporary = progress.with_suffix('.new')
        temporary.write_text(json.dumps({'build_signature': signature, 'completed': restored}, indent=2) + '\n')
        temporary.replace(progress)
        (b.output / 'completed.json').write_text(json.dumps(completed, indent=2) + '\n')
    records = [file_record(x, b.stage) for x in sorted(b.stage.rglob('*')) if x.is_file() or x.is_symlink()]
    manifest = {'schema': 1, 'arch': 'aarch64', 'libc': c['libc'], 'libdir': b.libdir,
                'init': c['init'], 'distro': c['distro'], 'components': completed,
                'sources': b.lock, 'files': records, 'build_signature': signature,
                'hardware_validation': 'NOT_TESTED_ON_GENTOO'}
    (b.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (b.output / 'components.json').write_text(json.dumps(ownership, indent=2) + '\n')
    shutil.copy2(ROOT / 'sources.lock', b.output / 'sources.lock')
    run([sys.executable, ROOT / 'scripts/check-tree.py', b.output])
    package = packages / f"vermeer-bsp-aarch64-{c['libc']}-{c['init']}.tar.xz"
    with tarfile.open(package, 'w:xz') as tar:
        tar.add(b.stage, arcname='rootfs', filter=archive_metadata)
        tar.add(b.output / 'manifest.json', arcname='manifest.json', filter=archive_metadata)
        tar.add(b.output / 'sources.lock', arcname='sources.lock', filter=archive_metadata)
    (packages / 'SHA256SUMS').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest() + '  ' + x.name + '\n'
                                               for x in sorted(packages.glob('*.tar.xz'))))
    run([sys.executable, ROOT / 'scripts/gentoo-packages.py', b.output])
    print('Built:', b.output, '\nRootfs files:', b.stage)


if __name__ == '__main__':
    main()
