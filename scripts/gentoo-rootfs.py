#!/usr/bin/env python3
"""Resumable Gentoo ARM64 preparation and three offline filesystem images."""
import argparse
import configparser
import ctypes
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid
import zipfile

PROJECT = Path(__file__).resolve().parents[1]
PHASES = ('fetch', 'extract', 'configure', 'packages', 'flatpak', 'kernel', 'sdk', 'bsp', 'waydroid', 'firmware', 'finalize', 'uboot', 'images')
PACKAGES = [
    'kde-plasma/plasma-meta', 'gui-apps/sddm', 'kde-apps/gwenview', 'www-client/firefox-bin',
    'kde-apps/dragon', 'kde-apps/ark', 'app-arch/unrar', 'dev-vcs/git', 'kde-apps/kate',
    'kde-apps/dolphin', 'kde-plasma/plasma-systemmonitor', 'kde-apps/kcalc',
    'net-p2p/qbittorrent', 'sys-apps/flatpak', 'app-admin/sudo', 'app-editors/nano',
    'app-misc/fastfetch', 'net-misc/networkmanager', 'net-misc/dhcpcd', 'net-misc/openssh', 'net-wireless/bluez',
    'media-video/pipewire', 'media-video/wireplumber', 'media-libs/alsa-ucm-conf', 'media-sound/alsa-utils',
    'sys-fs/btrfs-progs', 'sys-fs/dosfstools', 'sys-kernel/dracut', 'sys-apps/zram-generator', 'sys-auth/fprintd',
    'media-libs/libva', 'media-video/libva-utils', 'media-video/ffmpeg',
    'media-libs/libv4l', 'dev-util/vulkan-tools', 'dev-python/pygobject',
    'net-wireless/wireless-regdb',
    'net-wireless/iw', 'sys-auth/rtkit', 'dev-qt/qtvirtualkeyboard:6',
    'sys-power/power-profiles-daemon', 'kde-plasma/polkit-kde-agent',
    'net-vpn/wireguard-tools', 'net-vpn/openvpn', 'net-vpn/networkmanager-openvpn',
    'dev-libs/feedbackd::vermeer-gentoo',
    'dev-qt/qtsensors:6', 'dev-qt/qtmultimedia:6', 'media-gfx/exiv2',
    'kde-frameworks/extra-cmake-modules',
    'media-libs/gst-plugins-base', 'media-plugins/gst-plugins-meta',
    'dev-build/meson', 'dev-build/ninja', 'dev-build/cmake', 'dev-util/pkgconf',
    'dev-libs/glib', 'dev-libs/libgudev', 'dev-libs/protobuf-c', 'net-libs/libqrtr-glib',
    'dev-libs/json-c', 'dev-libs/libyaml', 'net-libs/gnutls', 'dev-libs/libgusb',
    'x11-libs/libdrm', 'media-libs/libjpeg-turbo', 'media-libs/tiff', 'dev-libs/libevent',
    'dev-qt/qtbase:6', 'dev-qt/qtdeclarative:6', 'dev-qt/qtwayland:6',
    'dev-python/jinja2', 'dev-python/pyyaml', 'dev-python/ply',
]
FLATPAKS = ('org.telegram.desktop', 'com.github.wwmm.easyeffects', 'org.kde.qmlkonsole',
            'md.obsidian.Obsidian')


def run(argv, **kw):
    print('+', ' '.join(str(x) for x in argv), flush=True)
    return subprocess.run([str(x) for x in argv], check=True, **kw)


def hash_file(path, kind='sha256'):
    digest = hashlib.new(kind)
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(data)
    return digest.hexdigest()


class Gentoo:
    def __init__(self, config):
        self.c = config
        self.work = (PROJECT / config['work_dir']).resolve()
        if self.work == PROJECT or not self.work.is_relative_to(PROJECT):
            raise ValueError('work_dir must be a dedicated directory below the project')
        self.work.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.work.chmod(0o700)
        self.root = self.work / 'root-tree/@'
        if not self.root.resolve().is_relative_to(self.work):
            raise ValueError('root-tree must stay inside its dedicated work_dir')
        self.downloads = self.work / 'downloads'
        self.downloads.mkdir(exist_ok=True)
        self.state_file = self.work / 'state.json'
        self.state = json.loads(self.state_file.read_text()) if self.state_file.exists() else {'completed': []}
        identity = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        if self.state.get('configuration') not in (None, identity):
            raise ValueError('Configuration changed: use a separate work_dir or review/update the checkpoint explicitly')
        self.state['configuration'] = identity
        for key in ('hostname', 'username'):
            if not re.fullmatch(r'[a-z][a-z0-9-]*', self.c[key]):
                raise ValueError('Invalid ' + key)
        for key in ('boot_mib', 'root_image_mib', 'home_image_mib', 'make_jobs'):
            if isinstance(config[key], bool) or int(config[key]) < 1:
                raise ValueError('Expected a positive integer: ' + key)
        if not 1000 <= int(config['uid']) < 65534:
            raise ValueError('Use a regular user UID supported by the namespace mapping')
        if not isinstance(config.get('disable_modem', False), bool):
            raise ValueError('disable_modem must be a JSON boolean')
        if not isinstance(config.get('waydroid', False), bool):
            raise ValueError('waydroid must be a JSON boolean')

    def packages_requested(self):
        return PACKAGES + (['app-containers/waydroid::vermeer-gentoo'] if self.c.get('waydroid', False) else [])

    def vpn_portage_config(self):
        self.write('/etc/portage/package.accept_keywords/vermeer-vpn',
                   'net-vpn/networkmanager-openvpn ~arm64\n')

    def waydroid_portage_config(self):
        if self.c.get('waydroid', False):
            self.write('/etc/portage/package.use/vermeer-waydroid',
                       'app-containers/lxc seccomp -apparmor\n'
                       'app-containers/waydroid -apparmor\n'
                       'sys-libs/libcap static-libs\n')
            self.write('/etc/portage/package.accept_keywords/vermeer-waydroid',
                       'app-containers/lxc ~arm64\n')

    def save(self):
        temporary = self.state_file.with_suffix('.new')
        with temporary.open('w') as stream:
            stream.write(json.dumps(self.state, indent=2) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(self.state_file)
        directory = os.open(self.work, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

    def write(self, path, data, mode=0o644):
        dest = self.root / path.lstrip('/')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(data)
        dest.chmod(mode)

    def get(self, url, path):
        if path.exists():
            return
        temporary = path.with_suffix(path.suffix + '.part')
        print('Download:', url, flush=True)
        with urllib.request.urlopen(url, timeout=60) as response, temporary.open('wb') as output:
            shutil.copyfileobj(response, output, 1024 * 1024)
        temporary.replace(path)

    def fetch(self):
        index = self.downloads / 'latest-stage3.txt'
        self.get(self.c['stage_index'], index)
        keyring = self.work / 'gentoo-release.gpg'
        key_data = Path(self.c['keyring']).read_bytes()
        if key_data.startswith(b'-----BEGIN PGP PUBLIC KEY BLOCK-----'):
            run(['gpg', '--batch', '--yes', '--dearmor', '--output', keyring, self.c['keyring']])
        else:
            keyring.write_bytes(key_data)
        run(['gpgv', '--keyring', keyring, index])
        match = re.search(r'^(\d{8}T\d{6}Z/stage3-arm64-systemd-[A-Za-z0-9]+\.tar\.xz) (\d+)\s*$', index.read_text(), re.M)
        if not match:
            raise ValueError('Unexpected signed stage3 index')
        relative, size = match.group(1), int(match.group(2))
        base = self.c['stage_index'].rsplit('/', 1)[0] + '/'
        archive = self.downloads / Path(relative).name
        signature = self.downloads / (archive.name + '.asc')
        self.get(base + relative, archive)
        self.get(base + relative + '.asc', signature)
        if archive.stat().st_size != size:
            raise ValueError('Truncated stage3 archive; remove the incomplete download and retry')
        run(['gpgv', '--keyring', keyring, signature, archive])
        self.state['stage3'] = {'url': base + relative, 'file': str(archive),
                                'size': size, 'sha512': hash_file(archive, 'sha512')}

    def extract(self):
        archive = Path(self.state['stage3']['file'])
        if hash_file(archive, 'sha512') != self.state['stage3']['sha512']:
            raise ValueError('Stage3 changed after verification')
        self.root.mkdir(parents=True, exist_ok=True)
        # Device nodes are supplied by devtmpfs at boot and bind mounts in chroot.
        # Creating host-backed device nodes is intentionally unavailable in a user namespace.
        run(['tar', 'xpf', archive, '--xattrs', '--xattrs-include=*.*', '--numeric-owner',
             '--exclude=./dev/console', '--exclude=./dev/null', '-C', self.root])
        header = (self.root / 'bin/bash').resolve().read_bytes()[:20]
        if header[:6] != b'\x7fELF\x02\x01' or header[18:20] != b'\xb7\x00':
            raise ValueError('Extracted /bin/bash is not ARM64 ELF')
        # Resolve a target absolute symlink without touching the host resolver file.
        resolver = self.root / 'etc/resolv.conf'
        resolver.unlink(missing_ok=True)
        resolver.write_bytes(Path('/etc/resolv.conf').read_bytes())

    def chroot(self, argv, **kw):
        mounted = []
        try:
            # Bubblewrap needs the chroot root to be a mount point so it can
            # change propagation inside its own mount namespace.
            run(['mount', '--bind', self.root, self.root])
            mounted.append(self.root)
            for name, source in (('dev', '/dev'), ('sys', '/sys')):
                target = self.root / name
                target.mkdir(exist_ok=True)
                run(['mount', '--rbind', source, target])
                mounted.append(target)
                run(['mount', '--make-rslave', target])
            pts = self.root / 'dev/pts'
            run(['mount', '-t', 'devpts', '-o', 'newinstance,ptmxmode=0666,mode=0620,gid=5', 'devpts', pts])
            mounted.append(pts)
            ptmx = self.root / 'dev/ptmx'
            run(['mount', '--bind', pts / 'ptmx', ptmx])
            mounted.append(ptmx)
            project_mount = self.root / 'opt/vermeer-build-rootfs-files'
            project_mount.mkdir(parents=True, exist_ok=True)
            run(['mount', '--bind', PROJECT, project_mount])
            mounted.append(project_mount)
            for kind, target in (('proc', self.root / 'proc'), ('tmpfs', self.root / 'run')):
                target.mkdir(parents=True, exist_ok=True)
                run(['mount', '-t', kind, '-o', 'nosuid,nodev', kind, target])
                mounted.append(target)
            shm = self.root / 'dev/shm'
            if shm.is_symlink():
                relative = Path(os.readlink(shm))
                shm = self.root / str(relative).lstrip('/') if relative.is_absolute() else shm.parent / relative
            if not shm.parent.resolve().is_relative_to(self.root.resolve()):
                raise ValueError('Target shared-memory path escapes rootfs')
            shm.mkdir(parents=True, exist_ok=True)
            run(['mount', '-t', 'tmpfs', '-o', 'nosuid,nodev,noexec,mode=1777', 'tmpfs', shm])
            mounted.append(shm)
            offload = os.environ.get('VERMEER_DISTCC') == '1'
            if offload:
                from compiler_offload import prepare_client, validate
                client = validate(self.root)
                raw_client = self.root / 'run/vermeer-distcc-client'
                raw_client.mkdir(parents=True, exist_ok=True)
                run(['mount', '--bind', client, raw_client])
                mounted.append(raw_client)
                wrappers = prepare_client(self.root, client)
                target = self.root / 'usr/lib/distcc/bin'
                target.mkdir(parents=True, exist_ok=True)
                run(['mount', '--bind', wrappers, target])
                mounted.append(target)
            environment = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
                           'HOME': '/root', 'USER': 'root', 'LOGNAME': 'root',
                           'LANG': 'C.UTF-8', 'TERM': os.environ.get('TERM', 'dumb'),
                           'QEMU_CPU': self.c.get('qemu_cpu', 'cortex-a76')}
            if offload:
                environment.update(FEATURES='distcc', DISTCC_HOSTS=os.environ.get('VERMEER_DISTCC_HOSTS', '127.0.0.1:3633/' + str(self.c['make_jobs'])),
                                   DISTCC_DIR='/var/tmp/portage/.distcc',
                                   EMERGE_DEFAULT_OPTS='--jobs=2 --load-average=' + str(len(os.sched_getaffinity(0))) + ' --autounmask=n')
            for name in ('http_proxy', 'https_proxy', 'all_proxy', 'no_proxy',
                         'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY'):
                if name in os.environ:
                    environment[name] = os.environ[name]
            return run(['chroot', self.root, *argv], env=environment, **kw)
        finally:
            libc = ctypes.CDLL(None, use_errno=True)
            for target in reversed(mounted):
                # All mounts belong to this private mount namespace. Detach each
                # tree directly, without relying on the host's mount/utab cache.
                if libc.umount2(os.fsencode(target), 2) != 0:
                    error = ctypes.get_errno()
                    if error not in (errno.EINVAL, errno.ENOENT):
                        raise OSError(error, os.strerror(error), str(target))

    def configure(self):
        c = self.c
        settings = f'''COMMON_FLAGS={shlex.quote(c['common_flags'])}
CFLAGS="${{COMMON_FLAGS}}"
CXXFLAGS="${{COMMON_FLAGS}}"
FCFLAGS="${{COMMON_FLAGS}}"
FFLAGS="${{COMMON_FLAGS}}"
MAKEOPTS="-j{int(c['make_jobs'])}"
VIDEO_CARDS="freedreno"
LLVM_TARGETS="AArch64 BPF"
ACCEPT_LICENSE={shlex.quote(c['accept_license'])}
GENTOO_MIRRORS={shlex.quote(c['mirrors'])}
EMERGE_DEFAULT_OPTS="--jobs=1 --autounmask=n"
'''
        previous = (self.root / 'etc/portage/make.conf').read_text()
        for key in re.findall(r'^(\w+)=', settings, re.M):
            previous = re.sub(r'^' + key + r'=.*\n?', '', previous, flags=re.M)
        self.write('/etc/portage/make.conf', previous.rstrip() + '\n' + settings)
        self.write('/etc/portage/package.use/vermeer', '''media-libs/mesa wayland vulkan opengl -llvm
media-video/ffmpeg vaapi
media-libs/gstreamer introspection
media-libs/gst-plugins-base introspection
media-libs/libv4l utils
kde-plasma/plasma-meta systemd -elogind bluetooth networkmanager sddm virtualkeyboard -webengine
media-video/pipewire sound-server pipewire-alsa bluetooth pulseaudio gstreamer -modemmanager -libcamera
www-client/firefox-bin wayland
''')
        network_flags = '-bluetooth -modemmanager' if c.get('disable_modem', False) else 'bluetooth modemmanager'
        self.write('/etc/portage/package.use/vermeer-modem', 'net-misc/networkmanager ' + network_flags + '\n')
        self.write('/etc/portage/package.use/vermeer-wifi', 'net-wireless/wpa_supplicant tkip\n')
        self.write('/etc/portage/package.accept_keywords/vermeer-apps',
                   'net-p2p/qbittorrent ~arm64\nnet-libs/libtorrent-rasterbar ~arm64\nsys-apps/zram-generator ~arm64\n')
        self.write('/etc/portage/package.mask/vermeer-source', 'dev-lang/rust\n')
        self.write('/etc/hostname', c['hostname'] + '\n')
        self.write('/etc/hosts', '127.0.0.1 localhost\n127.0.1.1 ' + c['hostname'] + '\n::1 localhost\n')
        self.write('/etc/timezone', c['timezone'] + '\n')
        self.write('/etc/locale.gen', c['locale'] + ' UTF-8\n')
        self.write('/etc/env.d/02locale', 'LANG="' + c['locale'] + '"\n')
        self.write('/etc/systemd/zram-generator.conf', '[zram0]\nzram-size = ' + str(c['zram_mib']) + '\ncompression-algorithm = lzo-rle\n')
        self.desktop_config()
        self.write('/etc/sudoers.d/10-wheel', '%wheel ALL=(ALL:ALL) ALL\n', 0o440)
        self.chroot(['/bin/bash', '-euc', r'''emerge-webrsync
eselect news list || [ "$?" -eq 1 ]
PAGER=cat eselect news read all
eselect profile list
python3 - <<'PY'
import re, subprocess
text=subprocess.check_output(['eselect','profile','list'],text=True)
choices=[(i,p) for i,p in re.findall(r'\[(\d+)\]\s+(\S+)',text) if 'arm64' in p and p.endswith('/desktop/plasma/systemd') and 'musl' not in p]
if not choices: raise SystemExit('No matching ARM64 glibc Plasma/systemd profile; inspect profile list')
subprocess.run(['eselect','profile','set',choices[-1][0]],check=True)
PY
locale-gen
env-update
'''])
        hashes = json.loads((PROJECT / c['password_hash_file']).read_text())
        users = (self.root / 'etc/passwd').read_text()
        if not any(line.startswith(c['username'] + ':') for line in users.splitlines()):
            self.chroot(['/usr/sbin/useradd', '-m', '-U', '-u', str(c['uid']), '-G', 'wheel,users', '-s', '/bin/bash', c['username']])
        self.chroot(['/usr/sbin/chpasswd', '-e'], input='root:' + hashes['root'] + '\n' + c['username'] + ':' + hashes['user'] + '\n', text=True)

    def packages(self):
        self.desktop_config()
        self.vpn_portage_config()
        self.waydroid_portage_config()
        shutil.copytree(PROJECT / 'portage', self.root / 'var/db/repos/vermeer-gentoo', dirs_exist_ok=True)
        self.write('/etc/portage/repos.conf/vermeer-gentoo.conf',
                   '[vermeer-gentoo]\nlocation = /var/db/repos/vermeer-gentoo\nmasters = gentoo\nauto-sync = no\n')
        self.write('/etc/portage/package.accept_keywords/vermeer-gentoo', '*/*::vermeer-gentoo ~arm64\n')
        self.write('/etc/portage/package.use/vermeer-feedback',
                   'dev-libs/feedbackd daemon -vala -introspection -gtk-doc -man\n'
                   'dev-libs/gmobile -vala -introspection -gtk-doc -man\n')
        self.write('/etc/portage/package.use/vermeer-wifi', 'net-wireless/wpa_supplicant tkip\n')
        rebuild = []
        for atom, patch in (
            ('media-video/ffmpeg-8.1.3', 'ffmpeg-8.1.3-vulkan-flip-coordinates.patch'),
            ('sys-auth/fprintd-1.94.3', 'fprintd-1.94.3-infinite-timeout.patch'),
            ('sys-auth/fprintd-1.94.3', 'fprintd-1.94.3-suspend-release.patch'),
            ('kde-plasma/kscreenlocker-6.7.6', 'kscreenlocker-6.7-start-authentication.patch'),
            ('kde-plasma/kscreenlocker-6.7.6', 'kscreenlocker-6.7-resume-authentication.patch'),
            ('kde-plasma/kwin-6.7.6', 'kwin-6.7-vermeer-auto-brightness.patch'),
            ('sys-power/power-profiles-daemon-0.30', 'power-profiles-daemon-0.30-qcom-cpufreq.patch'),
        ):
            path = '/etc/portage/patches/' + atom + '/' + patch
            content = (PROJECT / 'patches' / patch).read_text()
            target = self.root / path.lstrip('/')
            changed = not target.exists() or target.read_text() != content
            self.write(path, content)
            category, version = atom.split('/')
            installed = self.root / 'var/db/pkg' / category
            matching = (installed / version).exists() or any(installed.glob(version + '-r*'))
            if changed and matching and '=' + atom + '*' not in rebuild:
                rebuild.append('=' + atom + '*')
        self.remove_generic_firmware()
        # Bootstrap the documented Pillow -> Harfbuzz -> GLib -> docutils cycle.
        bootstrap = self.root / 'etc/portage/package.use/00-vermeer-bootstrap'
        if not self.state.get('pillow_bootstrapped'):
            bootstrap.write_text('dev-python/pillow -truetype\n')
            self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--oneshot', 'dev-python/pillow'])
            self.state['pillow_bootstrapped'] = True
            self.save()
        rust_mask = self.root / 'etc/portage/package.mask/00-vermeer-rust-bootstrap'
        if not (self.root / 'var/db/repos/vermeer-bootstrap/dev-lang/go-bootstrap').is_dir():
            if platform.machine() == 'aarch64':
                raise ValueError('Prepare the source-built Go bootstrap on the build PC with scripts/prepare-go-bootstrap.py')
            run([sys.executable, PROJECT / 'scripts/prepare-go-bootstrap.py', '--rootfs', self.root])
        self.write('/etc/portage/package.mask/vermeer-source',
                   'dev-lang/rust\n')
        rust_mask.unlink(missing_ok=True)

        self.chroot(['/usr/bin/emerge', '--usepkg=n',
                     '--getbinpkg=n', '--noreplace',
                     'dev-lang/rust-bin'])

        if rebuild:
            self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--oneshot', *rebuild])
        self.chroot(['/usr/bin/emerge', '--usepkg=n',
                     '--getbinpkg=n', '--update', '--deep',
                     '--newuse', '--oneshot', '@world', *self.packages_requested()])
        self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--oneshot', 'dev-lang/go-bootstrap'])
        self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--noreplace', *self.packages_requested()])
        if bootstrap.exists():
            bootstrap.unlink()
            self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--oneshot', '--newuse', 'dev-python/pillow'])
        timezone = self.root / 'usr/share/zoneinfo' / self.c['timezone']
        if not timezone.is_file():
            raise ValueError('Requested timezone not installed')
        localtime = self.root / 'etc/localtime'
        localtime.unlink(missing_ok=True)
        localtime.symlink_to('/usr/share/zoneinfo/' + self.c['timezone'])
        self.chroot(['/usr/sbin/visudo', '-cf', '/etc/sudoers'])
        self.chroot(['/bin/systemctl', 'enable', 'sddm', 'NetworkManager', 'bluetooth', 'fstrim.timer'])
        self.chroot(['/bin/systemctl', 'enable', 'sshd'])
        self.chroot(['/bin/systemctl', 'enable', 'systemd-resolved', 'systemd-timesyncd'])
        self.chroot(['/bin/systemctl', 'enable', 'power-profiles-daemon'])
        self.chroot(['/usr/bin/emerge', '--info'], stdout=(self.work / 'emerge-info.txt').open('w'))

    def desktop_config(self):
        self.write('/etc/locale.conf', 'LANG="' + self.c['locale'] + '"\n')
        self.write('/etc/xdg/plasmakeyboardrc', '[General]\nvibrationEnabled=true\nvibrationMs=10\n')
        self.write('/etc/xdg/powerdevilrc', ''.join(
            f'[{profile}][Display]\nLockBeforeTurnOffDisplay=true\n\n'
            f'[{profile}][SuspendAndShutdown]\nPowerButtonAction=64\n\n'
            for profile in ('AC', 'Battery', 'LowBattery')))
        self.write('/etc/xdg/kscreenlockerrc', '[Daemon]\nLockGrace=0\nLockOnResume=true\n')
        pam = self.root / 'etc/pam.d/kde-fingerprint'
        if pam.exists():
            content = pam.read_text()
            content = re.sub(r'(pam_fprintd\.so)([^\n]*)',
                             lambda m: m[1] + re.sub(r'\s+timeout=\S+', '', m[2]) + ' timeout=-1', content)
            pam.write_text(content)
        path = self.root / 'etc/sddm.conf'
        settings = configparser.ConfigParser(interpolation=None)
        settings.optionxform = str
        settings.read(path)
        for section in ('General', 'Theme', 'X11'):
            if not settings.has_section(section):
                settings.add_section(section)
        settings['General']['InputMethod'] = 'qtvirtualkeyboard'
        settings['General']['GreeterEnvironment'] = 'QT_SCALE_FACTOR=3,QT_IM_MODULE=qtvirtualkeyboard'
        settings['Theme']['Current'] = 'breeze'
        settings['X11']['EnableHiDPI'] = 'true'
        with path.open('w') as stream:
            settings.write(stream)

    def run_flatpak(self, arguments):
        if platform.machine() == 'aarch64':
            return self.chroot(['/usr/bin/env', 'FLATPAK_GL_DRIVERS=default',
                                '/usr/bin/flatpak', *arguments])
        executable = shutil.which('flatpak')
        if executable is None:
            raise ValueError('Install Flatpak on the build host for ARM64 image downloads')
        environment = {**os.environ, 'FLATPAK_GL_DRIVERS': 'default',
                       'FLATPAK_SYSTEM_DIR': str(self.root / 'var/lib/flatpak'),
                       'FLATPAK_CONFIG_DIR': str(self.root / 'etc/flatpak'),
                       'FLATPAK_SYSTEM_CACHE_DIR': str(self.work / 'flatpak-host-cache')}
        return run([executable, *arguments], env=environment)

    def flatpak(self):
        if platform.machine() == 'aarch64':
            self.chroot(['/usr/bin/bwrap', '--ro-bind', '/', '/', '/bin/true'])
        else:
            executable = shutil.which('bwrap')
            if executable is None:
                raise ValueError('Install Bubblewrap on the build host for Flatpak downloads')
            run([executable, '--ro-bind', '/', '/', '/bin/true'])
        self.run_flatpak(['--system', 'remote-add', '--if-not-exists', 'flathub', 'https://dl.flathub.org/repo/flathub.flatpakrepo'])
        for pattern in ('runtime/org.freedesktop.Platform.GL.nvidia-*/aarch64/*',
                        'runtime/org.freedesktop.Platform.VAAPI.nvidia/aarch64/*'):
            self.run_flatpak(['--system', 'mask', pattern])
        for app in FLATPAKS:
            self.run_flatpak(['--system', 'remote-info', '--arch=aarch64', 'flathub', app])
            self.run_flatpak(['--system', 'install', '--noninteractive', '--arch=aarch64', 'flathub', app])
        self.run_flatpak(['repair', '--system', '--reinstall-all'])
        for app in FLATPAKS:
            self.run_flatpak(['--system', 'info', '--arch=aarch64', app])

    def remove_generic_firmware(self):
        self.chroot(['/usr/bin/emerge', '--deselect', 'sys-kernel/linux-firmware'])
        if any((self.root / 'var/db/pkg/sys-kernel').glob('linux-firmware-*')):
            self.chroot(['/usr/bin/emerge', '--unmerge', '--ask=n', 'sys-kernel/linux-firmware'])
        self.write('/etc/portage/package.mask/vermeer-firmware',
                   '# Firmware is supplied by the verified device export.\nsys-kernel/linux-firmware\n')

    def waydroid(self):
        if not self.c.get('waydroid', False):
            return
        lock = json.loads((PROJECT / 'waydroid-images.lock').read_text())
        destination = self.root / 'etc/waydroid-extra/images'
        destination.mkdir(parents=True, exist_ok=True)
        for name, item in lock['images'].items():
            target = destination / (name + '.img')
            if target.is_file() and hash_file(target) == item['image_sha256']:
                continue
            if target.exists():
                raise ValueError('Existing Android image differs from the lock: ' + str(target))
            archive = self.downloads / item['filename']
            if archive.name != item['filename']:
                raise ValueError('Invalid image archive filename')
            if not archive.exists():
                temporary = archive.with_suffix('.download')
                with urllib.request.urlopen(item['url'], timeout=60) as source, temporary.open('wb') as output:
                    shutil.copyfileobj(source, output, 4 * 1024 * 1024)
                temporary.replace(archive)
            if archive.stat().st_size != item['size'] or hash_file(archive) != item['id']:
                raise ValueError('Android image archive checksum mismatch: ' + str(archive))
            temporary = target.with_suffix('.new')
            with zipfile.ZipFile(archive) as source:
                if source.namelist() != [name + '.img']:
                    raise ValueError('Unexpected Android archive contents')
                with source.open(name + '.img') as content, temporary.open('wb') as output:
                    shutil.copyfileobj(content, output, 4 * 1024 * 1024)
                    output.flush()
                    os.fsync(output.fileno())
            if hash_file(temporary) != item['image_sha256']:
                raise ValueError('Extracted Android image checksum mismatch')
            temporary.replace(target)
        self.write('/etc/modules-load.d/vermeer-waydroid.conf',
                   (PROJECT / 'configs/kernel/waydroid.modules').read_text())
        self.write('/etc/systemd/system/vermeer-waydroid-setup.service',
                   '[Unit]\nDescription=Configure Vermeer Android bridges\n'
                   'After=local-fs.target systemd-modules-load.service\n'
                   'Before=waydroid-container.service\n'
                   'ConditionPathExists=!/var/lib/vermeer-waydroid/configured.json\n'
                   '[Service]\nType=oneshot\nTimeoutStartSec=180\n'
                   'ExecStart=/usr/local/sbin/vermeer-waydroid-setup --initialize --uid ' +
                   str(self.c['uid']) + '\nRemainAfterExit=yes\n')
        self.write('/etc/systemd/system/waydroid-container.service.d/vermeer.conf',
                   '[Unit]\nRequires=vermeer-waydroid-setup.service\n'
                   'After=vermeer-waydroid-setup.service\n')
        self.chroot(['/bin/systemctl', 'enable', 'waydroid-container.service'])

    def firmware(self):
        from firmware_inputs import install, load
        if 'bsp' not in self.state['completed']:
            raise ValueError('Install the BSP before pinning device firmware')
        private = PROJECT / self.c['private_hardware']
        records = load(private)
        self.remove_generic_firmware()
        install(self.root, records)

    def bsp(self):
        bundle = PROJECT / self.c['bsp_bundle']
        manifest = json.loads((bundle / 'manifest.json').read_text())
        required = {'audio', 'sensors', 'camera', 'plasma-camera', 'fingerprint', 'fingerprint-ui', 'vaapi', 'haptics'}
        if self.c.get('waydroid', False):
            required.add('waydroid')
        if manifest['libc'] != 'glibc' or not required <= set(manifest['components']):
            raise ValueError('Build the full glibc BSP first; see GENTOO_INSTALL_3IMAGES.md')
        if not manifest.get('contains_private_inputs'):
            raise ValueError('Import your verified firmware/profile/TA/calibration before BSP installation')
        overlay = self.root / 'var/db/repos/vermeer'
        if overlay.is_symlink():
            raise ValueError('The generated Vermeer repository must not be a symlink')
        if overlay.exists():
            if (overlay / 'profiles/repo_name').read_text().strip() != 'vermeer':
                raise ValueError('Unexpected repository at ' + str(overlay))
            shutil.rmtree(overlay)
        shutil.copytree(bundle / 'packages/gentoo-overlay', overlay)
        shutil.copytree(bundle / 'packages/gentoo-distfiles', self.root / 'var/cache/distfiles', dirs_exist_ok=True)
        self.write('/etc/portage/repos.conf/vermeer.conf', '[vermeer]\nlocation = /var/db/repos/vermeer\nmasters = gentoo\npriority = 100\nauto-sync = no\n')
        self.write('/etc/portage/package.accept_keywords/vermeer', '*/*::vermeer ~arm64\n')
        self.chroot(['/bin/bash', '-euc',
            "find /var/db/repos/vermeer -name '*.ebuild' -exec ebuild {} manifest \\;"])
        atoms = json.loads((bundle / 'packages/gentoo-atoms.json').read_text())
        self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--oneshot',
                     *atoms, 'sys-apps/vermeer-bsp::vermeer'])
        ownership = json.loads((bundle / 'components.json').read_text())
        private_files = [item for item in manifest['files'] if item['path'] not in ownership]
        private_bundle = self.work / 'private-bundle'
        private_root = private_bundle / 'rootfs'
        private_root.mkdir(parents=True, exist_ok=True)
        for item in private_files:
            source, target = bundle / 'rootfs' / item['path'], private_root / item['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            if 'symlink' in item:
                if not target.is_symlink():
                    target.symlink_to(item['symlink'])
            else:
                shutil.copy2(source, target)
        private_manifest = {**manifest, 'components': [], 'files': private_files}
        (private_bundle / 'manifest.json').write_text(json.dumps(private_manifest, indent=2) + '\n')
        run([sys.executable, PROJECT / 'scripts/install.py', '--bundle', private_bundle,
             '--rootfs', self.root, '--replace-existing'])

    def kernel(self):
        c = json.loads((PROJECT / 'config.example.json').read_text())
        c.update(cross_compile=self.c['kernel_cross_compile'],
                 build_dir=self.c.get('kernel_build_dir', 'build/gentoo-image-kernel'),
                 output=str(Path(self.c['kernel_set']).parent))
        config = self.work / 'kernel-config.json'
        config.write_text(json.dumps(c, indent=2) + '\n')
        options = ['--disable-modem'] if self.c.get('disable_modem', False) else []
        if self.c.get('waydroid', False):
            options.append('--waydroid')
        run([sys.executable, PROJECT / 'scripts/build-kernel.py', '--config', config,
             '--btrfs', '--camera-loopback', *options])

    def sdk(self):
        sdk = self.work / 'sdk'
        sdk.mkdir(exist_ok=True)
        for name in ('usr/include', 'usr/lib', 'usr/lib64', 'usr/share', 'lib', 'lib64'):
            source = self.root / name
            if source.is_symlink():
                destination = sdk / name
                if not destination.is_symlink():
                    destination.symlink_to(os.readlink(source), target_is_directory=True)
            elif source.exists():
                destination = sdk / name
                destination.mkdir(parents=True, exist_ok=True)
                run(['cp', '-a', '--reflink=auto', str(source) + '/.', destination])
        uapi = PROJECT / self.c['kernel_set'] / 'uapi/usr/include'
        run(['cp', '-a', str(uapi) + '/.', sdk / 'usr/include'])
        c = json.loads((PROJECT / 'config.example.json').read_text())
        c.update(cross_compile='', sysroot='/opt/vermeer-build-rootfs-files/' +
                 str(sdk.relative_to(PROJECT)),
                 build_dir=self.c.get('bsp_build_dir', 'build/gentoo-image-bsp'),
                 output=self.c['bsp_bundle'], qt_host_path='/usr', common_flags=self.c['common_flags'])
        if not self.c.get('waydroid', False):
            c['components'] = [name for name in c['components'] if name != 'waydroid']
        if 'usb' not in c['components']:
            c['components'].append('usb')
        if 'plasma-camera' not in c['components']:
            c['components'].append('plasma-camera')
        config = self.work / 'bsp-config.json'
        config.write_text(json.dumps(c, indent=2) + '\n')
        self.chroot(['/usr/bin/python3', '/opt/vermeer-build-rootfs-files/scripts/build.py',
                     '--config', '/opt/vermeer-build-rootfs-files/' + str(config.relative_to(PROJECT))])
        private = PROJECT / self.c['private_hardware']
        run([sys.executable, PROJECT / 'scripts/import-private.py', '--bundle', PROJECT / self.c['bsp_bundle'],
             '--input', private, '--manifest', private / 'inputs.json'])

    def finalize(self):
        self.desktop_config()
        self.vpn_portage_config()
        self.waydroid_portage_config()
        self.write('/usr/local/sbin/vermeer-update-gentoo',
                   (PROJECT / 'scripts/update-gentoo.py').read_text(), 0o755)
        self.write('/usr/share/doc/vermeer/UPDATING_GENTOO.md',
                   (PROJECT / 'docs/maintenance/UPDATING_GENTOO.md').read_text())
        self.chroot(['/usr/bin/emerge', '--usepkg=n', '--getbinpkg=n', '--noreplace',
                     *self.packages_requested(), 'sys-apps/vermeer-bsp::vermeer'])
        from firmware_inputs import load, verify
        verify(self.root, load(PROJECT / self.c['private_hardware']))
        kernel = (PROJECT / self.c['kernel_set']).resolve()
        release = (kernel / 'kernelrelease').read_text().strip()
        config = (kernel / 'kernel.config').read_text().splitlines()
        if 'CONFIG_EXTRA_FIRMWARE=""' not in config:
            raise ValueError('Use filesystem firmware from the device export, without embedded firmware')
        boot_drivers = ('BTRFS_FS', 'BLK_DEV_SD', 'SCSI_UFSHCD', 'SCSI_UFSHCD_PLATFORM',
                        'SCSI_UFS_QCOM', 'PHY_QCOM_QMP_UFS', 'PINCTRL_SM8550',
                        'REGULATOR_QCOM_RPMH', 'DEVTMPFS')
        for driver in boot_drivers:
            if 'CONFIG_' + driver + '=y' not in config:
                raise ValueError('This initramfs requires the boot driver built in: ' + driver)
        shutil.copytree(kernel / 'rootfs', self.root, dirs_exist_ok=True, symlinks=True)
        boot = self.root / 'boot'
        boot.mkdir(exist_ok=True)
        for name in ('Image.gz', 'sm8550-xiaomi-vermeer.dtb'):
            shutil.copy2(kernel / name, boot / name)
        self.chroot(['/sbin/depmod', release])
        self.chroot(['/usr/bin/env', 'DRACUT_NO_MKNOD=1', '/usr/bin/dracut', '--force',
                     '--no-hostonly', '--no-hostonly-cmdline', '--no-kernel', '--add', 'btrfs',
                     '--install', '/usr/lib/firmware/qcom/a740_sqe.fw /usr/lib/firmware/qcom/gmu_gen70200.bin /usr/lib/firmware/qcom/sm8550/a740_zap.mbn',
                     '--kver', release, '/boot/initramfs.img'])
        self.initramfs_devices(boot / 'initramfs.img')
        if not 0 < (boot / 'initramfs.img').stat().st_size <= 128 * 1024 * 1024:
            raise ValueError('Initramfs must fit the U-Boot 128 MiB ramdisk buffer')
        self.chroot(['/usr/bin/lsinitrd', '/boot/initramfs.img'], stdout=(self.work / 'lsinitrd.txt').open('w'))
        if 'fs_uuid' not in self.state:
            self.state['fs_uuid'] = {'root': str(uuid.uuid4()), 'home': str(uuid.uuid4()), 'boot': uuid.uuid4().hex[:8].upper()}
            self.save()
        ids = self.state['fs_uuid']
        fat_uuid = ids['boot'][:4] + '-' + ids['boot'][4:]
        self.write('/etc/fstab', f'''UUID={ids['root']} / btrfs noatime,compress=zstd:3,subvol=@ 0 0
UUID={ids['home']} /home btrfs noatime,compress=zstd:3 0 0
UUID={fat_uuid} /boot vfat umask=0077,noatime 0 2
''')
        self.write('/usr/local/libexec/vermeer-grow-filesystems', f'''#!/bin/sh
set -eu
test "$(findmnt -n -o FSTYPE /)" = btrfs
test "$(findmnt -n -o FSTYPE /home)" = btrfs
test "$(findmnt -n -o UUID /)" = {shlex.quote(ids['root'])}
test "$(findmnt -n -o UUID /home)" = {shlex.quote(ids['home'])}
btrfs filesystem resize max /
btrfs filesystem resize max /home
touch /var/lib/vermeer-firstboot/resized
sync
''', 0o755)
        self.write('/etc/systemd/system/vermeer-grow-filesystems.service', '''[Unit]
Description=Grow the installed Gentoo Btrfs filesystems
After=local-fs.target
RequiresMountsFor=/ /home
ConditionPathExists=!/var/lib/vermeer-firstboot/resized
[Service]
Type=oneshot
StateDirectory=vermeer-firstboot
ExecStart=/usr/local/libexec/vermeer-grow-filesystems
[Install]
WantedBy=multi-user.target
''')
        self.chroot(['/usr/bin/systemd-sysusers'])
        self.chroot(['/usr/bin/systemd-tmpfiles', '--create', '--exclude-prefix=/dev',
                     '--exclude-prefix=/sys', '--exclude-prefix=/proc', '--exclude-prefix=/run'])
        self.chroot(['/bin/chown', '-R', 'fastrpc:fastrpc', '/var/lib/hexagonrpcd'])
        user_home = self.root / 'home' / self.c['username']
        login_home = '/home/' + self.c['username']
        self.chroot(['/usr/bin/env', 'HOME=' + login_home, 'XDG_CONFIG_HOME=' + login_home + '/.config',
                     '/bin/systemctl', '--user', '--no-reload', 'enable',
                     'vermeer-camera-compat.service', 'vermeer-audio-hotplug.path',
                     'pipewire.socket', 'pipewire-pulse.socket', 'wireplumber.service'])
        self.chroot(['/bin/systemctl', 'enable', 'vermeer-grow-filesystems.service'])
        self.chroot(['/bin/systemctl', 'enable', 'systemd-resolved', 'systemd-timesyncd', 'power-profiles-daemon'])
        self.chroot(['/bin/systemctl', 'enable', 'vermeer-usb-serial.service', 'serial-getty@ttyGS0.service'])
        self.chroot(['/usr/bin/glib-compile-schemas', '/usr/share/glib-2.0/schemas'])
        if self.c.get('disable_modem', False):
            self.chroot(['/bin/systemctl', 'mask', 'ModemManager.service'])
            self.write('/etc/wireplumber/wireplumber.conf.d/55-vermeer-no-modem-audio.conf',
                       'monitor.alsa.rules = [\n  {\n'
                       '    matches = [ { device.name = "alsa_card.platform-sound" } ]\n'
                       '    actions = { update-props = { api.acp.disable-pro-audio = true } }\n'
                       '  }\n]\n')
        self.chroot(['/sbin/ldconfig'])
        dependencies = json.loads((PROJECT / self.c['bsp_bundle'] / 'dependencies.json').read_text())
        libraries = ['/' + name for name, needed in dependencies.items() if needed and
                     not name.startswith('usr/local/share/vermeer-waydroid/')]
        self.chroot(['/usr/bin/python3', '-c', r'''
import subprocess, sys
failed = []
for name in sys.argv[1:]:
    result = subprocess.run(['ldd', name], capture_output=True, text=True)
    output = result.stdout + result.stderr
    if result.returncode or 'not found' in output:
        failed.append(name)
        print(name, output, sep='\n', file=sys.stderr)
if failed:
    raise SystemExit('Unresolved BSP runtime dependencies: ' + ', '.join(failed))
print('BSP runtime library resolution: PASS')
''', *libraries])
        packages = sorted(str(item.relative_to(self.root / 'var/db/pkg'))
                          for category in (self.root / 'var/db/pkg').iterdir() if category.is_dir()
                          for item in category.iterdir() if item.is_dir())
        (self.work / 'package-list.txt').write_text('\n'.join(packages) + '\n')
        self.write('/usr/share/vermeer-build/build.json', json.dumps({
            'stage3': {key: self.state['stage3'][key] for key in ('url', 'sha512')},
            'sources': json.loads((PROJECT / 'sources.lock').read_text()),
            'kernelrelease': release, 'common_flags': self.c['common_flags'],
            'packages': packages, 'hardware_validation': 'NOT_TESTED_ON_GENTOO',
        }, indent=2) + '\n')
        self.write('/etc/machine-id', '')
        for key in (self.root / 'etc/ssh').glob('ssh_host_*'):
            key.unlink()
        # The offline BSP archives are needed for reinstalling its local ebuilds.
        # Keep those verified files while dropping ordinary downloadable caches.
        bsp_distfiles = PROJECT / self.c['bsp_bundle'] / 'packages/gentoo-distfiles'
        distfiles = self.root / 'var/cache/distfiles'
        for source in bsp_distfiles.iterdir():
            cached = distfiles / source.name
            if not source.is_file() or source.is_symlink() or not cached.is_file() or cached.is_symlink() or hash_file(source) != hash_file(cached):
                raise ValueError('Offline BSP archive changed after installation: ' + source.name)
        keep = {source.name for source in bsp_distfiles.iterdir()}
        bootstrap_manifest = self.root / 'var/db/repos/vermeer-bootstrap/dev-lang/go-bootstrap/Manifest'
        if bootstrap_manifest.exists():
            for entry in bootstrap_manifest.read_text().splitlines():
                parts = entry.split()
                if parts[0] != 'DIST':
                    continue
                path = distfiles / parts[1]
                expected = parts[parts.index('SHA512') + 1]
                if not path.is_file() or path.is_symlink() or hash_file(path, 'sha512') != expected:
                    raise ValueError('Source-built Go bootstrap archive changed: ' + parts[1])
                keep.add(parts[1])
        for path in distfiles.iterdir():
            if path.name not in keep:
                if path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
                else:
                    path.unlink()
        for directory, mode in (('var/tmp/portage', 0o775), ('tmp', 0o1777)):
            temporary = self.root / directory
            if temporary.exists():
                shutil.rmtree(temporary)
            temporary.mkdir(parents=True, mode=mode)
        home = self.work / 'home-tree'
        home.mkdir(exist_ok=True)
        if user_home.exists():
            destination = home / self.c['username']
            for source in user_home.rglob('*'):
                target = destination / source.relative_to(user_home)
                if source.is_symlink() and target.is_symlink():
                    if not target.parent.resolve().is_relative_to(home.resolve()):
                        raise ValueError('Home template symlink parent escapes the build tree')
                    target.unlink()
            shutil.copytree(user_home, destination, dirs_exist_ok=True, symlinks=True)
            shutil.rmtree(user_home)
        os.chown(home / self.c['username'], self.c['uid'], self.c['uid'])
        for path in home.rglob('*'):
            os.chown(path, self.c['uid'], self.c['uid'], follow_symlinks=False)
        self.write('/etc/resolv.conf', '')
        self.state['kernelrelease'] = release

    def initramfs_devices(self, image):
        """Serialize early device nodes without mknod privileges on the PC."""
        config = json.loads((self.work / 'kernel-config.json').read_text())
        flavor = 'kernel-btrfs-waydroid' if self.c.get('waydroid', False) else 'kernel-btrfs'
        tool = PROJECT / config['build_dir'] / flavor / 'usr/gen_init_cpio'
        marker = self.work / 'early_cpio'
        marker.write_text('1\n')
        listing = self.work / 'initramfs-devices.list'
        listing.write_text('dir /dev 0755 0 0\n'
                           'nod /dev/console 0600 0 0 c 5 1\n'
                           'nod /dev/null 0666 0 0 c 1 3\n'
                           'nod /dev/kmsg 0600 0 0 c 1 11\n'
                           'nod /dev/random 0666 0 0 c 1 8\n'
                           'nod /dev/urandom 0666 0 0 c 1 9\n'
                           'file /early_cpio ' + str(marker) + ' 0644 0 0\n')
        temporary = image.with_suffix('.new')
        with temporary.open('wb') as output:
            run([tool, '-t', '0', listing], stdout=output)
            with image.open('rb') as original:
                shutil.copyfileobj(original, output)
            output.flush()
            os.fsync(output.fileno())
        temporary.replace(image)

    def images(self):
        from firmware_inputs import load, verify
        verify(self.root, load(PROJECT / self.c['private_hardware']))
        from importlib.util import module_from_spec, spec_from_file_location
        spec = spec_from_file_location('vermeer_host_tools', PROJECT / 'scripts/fetch-host-tools.py')
        host_tools = module_from_spec(spec)
        spec.loader.exec_module(host_tools)
        local_tools = host_tools.mtools()
        btrfs_tools = host_tools.btrfs_tools()
        os.environ['PATH'] = os.pathsep.join((str(btrfs_tools), str(local_tools), os.environ.get('PATH', '')))
        for command in ('mkfs.btrfs', 'mkfs.vfat', 'mcopy', 'img2simg', 'fsck.fat', 'btrfs'):
            if not shutil.which(command):
                raise ValueError('Install host image tool before continuing: ' + command)
        images = self.work / 'images'
        if images.is_symlink():
            raise ValueError('Image output directory must not be a symlink')
        images.mkdir(exist_ok=True, mode=0o700)
        for label in ('linux_boot', 'gentoo_root', 'gentoo_home'):
            for suffix in ('.raw', '.img'):
                output = images / (label + suffix)
                if output.exists() or output.is_symlink():
                    raise ValueError('Preserve/remove the previous image before retry: ' + str(output))
        ids = self.state['fs_uuid']
        raw = images / 'gentoo_root.raw'
        home = images / 'gentoo_home.raw'
        boot = images / 'linux_boot.raw'
        for path, size in ((raw, self.c['root_image_mib']), (home, self.c['home_image_mib']), (boot, self.c['boot_mib'])):
            if path.exists() or path.is_symlink():
                raise ValueError('Preserve/remove the previous partial image before retry: ' + str(path))
            with path.open('wb') as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.truncate(int(size) * 1024 * 1024)
        run(['mkfs.btrfs', '-K', '-U', ids['root'], '-L', 'gentoo_root',
             '--rootdir', self.root.parent, '--subvol', 'default:@', '--compress', 'zstd:3', '--shrink', raw])
        run(['mkfs.btrfs', '-K', '-U', ids['home'], '-L', 'gentoo_home', '--rootdir', self.work / 'home-tree', home])
        if raw.stat().st_size > int(self.c['root_image_mib']) * 1024 * 1024:
            raise ValueError('Compressed rootfs exceeds root_image_mib; increase it before creating flash images')
        run(['mkfs.vfat', '-F', '32', '-S', '4096', '-s', '1', '-i', ids['boot'], '-n', 'LINUX_BOOT', boot])
        boot_tree = self.work / 'boot-tree/EFI/vermeer/linux'
        boot_tree.mkdir(parents=True, exist_ok=True)
        for name in ('Image.gz', 'sm8550-xiaomi-vermeer.dtb', 'initramfs.img'):
            shutil.copy2(self.root / 'boot' / name, boot_tree / name)
        extra = self.c.get('linux_extra_args', 'earlycon clk_ignore_unused pd_ignore_unused plymouth.ignore-serial-consoles')
        (boot_tree.parents[0] / 'boot.env').write_text(
            'vermeer_config_version=2\nlinux_args=' + extra + ' console=ttyGS0 console=tty0 root=UUID=' + ids['root'] +
            ' rootfstype=btrfs rootflags=subvol=@ rootwait rw\nlinux_kernel_sha256=' + hash_file(boot_tree / 'Image.gz') +
            '\nlinux_dtb_sha256=' + hash_file(boot_tree / 'sm8550-xiaomi-vermeer.dtb') +
            '\nlinux_initrd_sha256=' + hash_file(boot_tree / 'initramfs.img') + '\n')
        run(['mcopy', '-i', boot, '-s', str(boot_tree.parents[2] / 'EFI'), '::/'])
        run(['btrfs', 'check', '--readonly', '--check-data-csum', raw])
        run(['btrfs', 'check', '--readonly', '--check-data-csum', home])
        run(['fsck.fat', '-n', boot])
        expected = ((raw, ids['root']), (home, ids['home']),
                    (boot, ids['boot'][:4] + '-' + ids['boot'][4:]))
        for path, identifier in expected:
            actual = subprocess.check_output(['blkid', '-p', '-s', 'UUID', '-o', 'value', str(path)], text=True).strip()
            if actual != identifier:
                raise ValueError('Image UUID differs from the target fstab: ' + str(path))
        results = {}
        for source, label in ((boot, 'linux_boot'), (raw, 'gentoo_root'), (home, 'gentoo_home')):
            destination = images / (label + '.img')
            if destination.exists() or destination.is_symlink():
                raise ValueError('Refusing to overwrite an image: ' + str(destination))
            run(['img2simg', source, destination, '4096'])
            destination.chmod(0o600)
            with destination.open('rb') as stream:
                os.fsync(stream.fileno())
            results[label] = {'file': destination.name, 'expanded_bytes': source.stat().st_size,
                              'sparse_bytes': destination.stat().st_size, 'sha256': hash_file(destination)}
        (images / 'manifest.json').write_text(json.dumps({'images': results, 'fs_uuid': ids,
            'kernelrelease': self.state['kernelrelease'], 'format': 'Android sparse v1',
            'sources': json.loads((PROJECT / 'sources.lock').read_text()),
            'stage3': {key: self.state['stage3'][key] for key in ('url', 'sha512')},
            'phone_boot_test': 'NOT_TESTED'}, indent=2) + '\n')
        (images / 'SHA256SUMS').write_text(''.join(v['sha256'] + '  ' + v['file'] + '\n' for v in results.values()))
        print('Images created:', images, '\nNo device was flashed.')

    def uboot(self):
        config = self.work / 'kernel-config.json'
        run([sys.executable, PROJECT / 'scripts/build-uboot.py', '--config', config])


def namespace_setup(work):
    run(['mount', '--make-rprivate', '/'])
    if platform.machine() == 'aarch64':
        return
    directory = work / 'binfmt'
    directory.mkdir(exist_ok=True)
    run(['mount', '-t', 'binfmt_misc', 'binfmt_misc', directory])
    qemu = PROJECT / 'build/host-tools/qemu-aarch64'
    if not qemu.is_file():
        raise ValueError('Run scripts/fetch-host-tools.py first')
    magic = r'\x7fELF\x02\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x02\x00\xb7\x00'
    mask = r'\xff\xff\xff\xff\xff\xff\xff\x00\xff\xff\xff\xff\xff\xff\xff\xff\xfe\xff\xff\xff'
    (directory / 'register').write_text(':vermeer-aarch64:M::' + magic + ':' + mask + ':' + str(qemu) + ':F\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['plan', 'status', 'probe', 'shell', 'all', *PHASES])
    local = PROJECT / 'config.gentoo-image.local.json'
    p.add_argument('--config', type=Path, default=local if local.exists() else PROJECT / 'gentoo-image.example.json')
    p.add_argument('--redo', action='store_true')
    p.add_argument('--inside-namespace', action='store_true', help=argparse.SUPPRESS)
    a = p.parse_args()
    config = json.loads(a.config.read_text())
    if a.phase == 'plan':
        print((PROJECT / 'BUILD-PLAN.md').read_text()); return
    b = Gentoo(config)
    if a.phase == 'status':
        print(json.dumps(b.state, indent=2)); return
    if not a.inside_namespace and (b.work / 'native-worker.json').exists():
        raise SystemExit('A native worker owns this build. Use ./continue-gentoo.sh or ./continue-gentoo.sh status.')
    if a.phase == 'all' and not a.inside_namespace:
        logs = b.work / 'logs'
        logs.mkdir(exist_ok=True)
        for phase in PHASES:
            if phase in b.state['completed'] and not a.redo:
                continue
            log = logs / (time.strftime('%Y%m%d-%H%M%S') + '-' + phase + '.log')
            command = [sys.executable, str(Path(__file__).resolve()), phase,
                       '--config', str(a.config.resolve())]
            if a.redo:
                command.append('--redo')
            print('Phase:', phase, 'Log:', log, flush=True)
            with log.open('wb') as stream:
                process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                for line in process.stdout:
                    stream.write(line)
                    stream.flush()
                    sys.stdout.buffer.write(line)
                    sys.stdout.buffer.flush()
                result = process.wait()
            if result:
                raise SystemExit(result)
            b.state = json.loads(b.state_file.read_text())
        return
    if not a.inside_namespace:
        lock = (b.work / 'build.lock').open('a')
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Another build or shell is using this work_dir; check its log first')
    if a.phase != 'fetch' and not a.inside_namespace:
        run([sys.executable, PROJECT / 'scripts/fetch-host-tools.py'])
        command = ['unshare', '--mount', '--pid', '--mount-proc', '--uts', '--ipc', '--fork', '--kill-child', '--propagation', 'private', '--user']
        if os.geteuid() != 0:
            command += ['--map-auto', '--map-root-user']
        else:
            command += ['--map-users=0:0:65536', '--map-groups=0:0:65536']
        command += [sys.executable, str(Path(__file__).resolve()), a.phase, '--config', str(a.config.resolve()), '--inside-namespace']
        if a.redo:
            command.append('--redo')
        raise SystemExit(subprocess.run(command).returncode)
    if a.inside_namespace:
        namespace_setup(b.work)
    if a.phase == 'shell':
        b.chroot(['/bin/bash', '-l']); return
    if a.phase == 'probe':
        b.chroot(['/bin/bash', '-euc', 'uname -m\ngcc -dumpmachine\nid\n'
                  "python3 -c 'import pty,termios,os; a,b=pty.openpty(); termios.tcgetattr(b); os.fchown(b,250,250); os.close(a); os.close(b); print(\"PTY and Portage ownership: PASS\")'\n"])
        return
    selected = PHASES if a.phase == 'all' else [a.phase]
    for phase in selected:
        if phase in b.state['completed'] and not a.redo:
            print('Completed, skipping:', phase); continue
        position = PHASES.index(phase)
        if any(previous not in b.state['completed'] for previous in PHASES[:position]):
            raise ValueError('Complete the earlier phases first: ' + ', '.join(PHASES[:position]))
        if a.redo:
            # Later results were produced from the old input. Keep their files
            # for review, but never report those checkpoints as current.
            b.state['completed'] = [item for item in b.state['completed'] if PHASES.index(item) < position]
            b.save()
        getattr(b, phase)()
        if phase not in b.state['completed']:
            b.state['completed'].append(phase)
        b.save()
        print('Checkpoint:', phase, flush=True)


if __name__ == '__main__':
    main()
