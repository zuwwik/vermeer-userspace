"""Component recipes. Base distribution packages must already be in the SDK."""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RECIPES = {
    'haptics': {'depends': [], 'sdk': ['libc'], 'source': 'vermeer-userspace'},
    'controls': {'depends': [], 'sdk': [], 'source': 'vermeer-userspace'},
    'kde-controls': {'depends': ['controls'], 'sdk': ['kscreen-doctor'], 'source': 'vermeer-userspace'},
    'usb': {'depends': [], 'sdk': [], 'source': 'vermeer-userspace'},
    'audio': {'depends': [], 'sdk': ['alsa-ucm-conf', 'pipewire', 'wireplumber'], 'source': 'vermeer-audio'},
    'hexagonrpc': {'depends': [], 'sdk': ['glib-2.0', 'libqrtr-glib'], 'source': 'hexagonrpc'},
    'libssc': {'depends': ['hexagonrpc'], 'sdk': ['glib-2.0', 'protobuf-c'], 'source': 'libssc'},
    'sensors': {'depends': ['libssc'], 'sdk': ['gudev-1.0', 'polkit-gobject-1'], 'source': 'iio-sensor-proxy'},
    'libcamera': {'depends': [], 'sdk': ['libudev', 'libyaml', 'libdrm', 'libjpeg', 'libtiff-4', 'gnutls'], 'source': 'vermeer-libcamera'},
    'pipewire-camera': {'depends': ['libcamera'], 'sdk': ['libcamera', 'libspa-0.2'], 'source': 'pipewire'},
    'camera': {'depends': ['pipewire-camera'], 'sdk': ['python3', 'pygobject', 'gstreamer', 'v4l2loopback'], 'source': 'vermeer-camera'},
    'plasma-camera': {'depends': ['camera'], 'sdk': ['Qt6Sensors', 'Qt6Multimedia', 'exiv2'], 'source': 'vermeer-plasma-camera'},
    'qcbor': {'depends': [], 'sdk': [], 'source': 'QCBOR'},
    'qcomtee': {'depends': ['qcbor'], 'sdk': ['kernel QTEE UAPI headers'], 'source': 'libqcomtee'},
    'qtee-supplicant': {'depends': ['qcomtee'], 'sdk': [], 'source': 'vermeer-qtee-supplicant'},
    'fingerprint-backend': {'depends': ['qtee-supplicant'], 'sdk': ['kernel Goodix UAPI headers'], 'source': 'vermeer-fingerprint'},
    'libfprint': {'depends': ['fingerprint-backend'], 'sdk': ['gio-unix-2.0', 'gusb', 'gudev-1.0'], 'source': 'vermeer-libfprint'},
    'fingerprint-ui': {'depends': [], 'sdk': ['Qt6Gui', 'Qt6Qml', 'Qt6Quick', 'Qt6DBus', 'Qt6WaylandClient'], 'source': 'vermeer-fingerprint'},
    'fingerprint': {'depends': ['libfprint'], 'sdk': ['fprintd'], 'source': 'vermeer-fingerprint'},
    'vaapi': {'depends': [], 'sdk': ['libva', 'libdrm', 'libstdc++'], 'source': 'qcom-va-driver'},
    'libglibutil': {'depends': [], 'sdk': ['glib-2.0'], 'source': 'libglibutil'},
    'libgbinder': {'depends': ['libglibutil'], 'sdk': ['glib-2.0'], 'source': 'libgbinder'},
    'waydroid': {'depends': ['sensors', 'camera', 'vaapi', 'libgbinder'], 'sdk': ['waydroid', 'lxc', 'wayland-client'], 'source': 'vermeer-userspace'},
}


def run(b, argv, **kwargs):
    print('+', ' '.join(str(v) for v in argv), flush=True)
    return subprocess.run([str(v) for v in argv], env=b.env, check=True, **kwargs)


def systemd(b):
    return b.c['init'] == 'systemd'


def tree(b, source, target):
    shutil.copytree(source, b.stage / target.lstrip('/'), dirs_exist_ok=True, symlinks=True)


def cmake(b, name, source, options=(), prefix='/usr'):
    dest = b.work / name
    run(b, ['cmake', '-S', source, '-B', dest, '-G', 'Ninja',
            '-DCMAKE_TOOLCHAIN_FILE=' + str(b.cmake), '-DCMAKE_BUILD_TYPE=Release',
            '-DCMAKE_INSTALL_PREFIX=' + prefix, '-DCMAKE_INSTALL_LIBDIR=' + b.libdir, *options])
    if name == 'fingerprint-ui' and '-DHAVE_KDE_OVERLAY' not in (dest / 'build.ninja').read_text():
        raise ValueError('KDE FOD requires matching Qt WaylandClient and GuiPrivate target development files')
    run(b, ['cmake', '--build', dest, '-j', b.jobs])
    subprocess.run(['cmake', '--install', str(dest)], check=True,
                   env={**b.env, 'DESTDIR': str(b.stage)})


def build_component(b, name):
    s = b.source(RECIPES[name]['source'])
    userspace = lambda: b.source('vermeer-userspace')
    if name == 'haptics':
        run(b, ['make', '-C', s / 'haptics', 'CC=' + b.cc,
                'CFLAGS=' + b.env['CFLAGS'], 'LDFLAGS=' + b.env['LDFLAGS']])
        run(b, ['make', '-C', s / 'haptics', 'install', 'DESTDIR=' + str(b.stage), 'CC=' + b.cc])
    elif name == 'controls':
        for source, dest in [('toggle-flash.sh', 'vermeer-toggle-flash'),
                             ('vermeer-adsp-dump.py', 'vermeer-adsp-dump'),
                             ('vermeer-audio-hotplug.py', 'vermeer-audio-hotplug')]:
            b.put(s / 'power' / source, '/usr/local/libexec/' + dest, 0o755)
        for rule in ('71-vermeer-torch.rules', '75-vermeer-adsp-dump.rules'):
            b.put(s / 'power' / rule, '/etc/udev/rules.d/' + rule)
        if systemd(b):
            b.put(s / 'power/vermeer-adsp-dump@.service', '/etc/systemd/system/vermeer-adsp-dump@.service')
            for unit in ('vermeer-audio-hotplug.path', 'vermeer-audio-hotplug.service'):
                b.put(s / 'power' / unit, '/etc/systemd/user/' + unit)
    elif name == 'kde-controls':
        b.put(s / 'power/vermeer-controls.py', '/usr/local/bin/vermeer-controls', 0o755)
        for path in (s / 'power').glob('*.desktop'):
            b.put(path, '/usr/local/share/applications/' + path.name)
    elif name == 'usb':
        b.put(s / 'rootfs/vermeer-usb-serial', '/usr/local/sbin/vermeer-usb-serial', 0o755)
        if systemd(b):
            b.put(s / 'rootfs/vermeer-usb-serial.service', '/etc/systemd/system/vermeer-usb-serial.service')
    elif name == 'audio':
        tree(b, s / 'ucm2', '/usr/share/alsa/ucm2')
        topology = b.source('audioreach-topology')
        run(b, ['python3', s / 'build-vermeer-topology.py', topology])
        # Rebuild media topology; amplifier firmware remains a private input.
        b.put(s / 'SM8550-VERMEER-tplg.bin', '/lib/firmware/qcom/sm8550/SM8550-VERMEER-tplg.bin')
        for path in ('51-vermeer-alsa.conf', '54-vermeer-bluetooth.conf'):
            b.put(s / 'voice' / path, '/etc/wireplumber/wireplumber.conf.d/' + path)
        b.put(s / 'voice/53-vermeer-headset.conf', '/etc/pipewire/pipewire.conf.d/53-vermeer-headset.conf')
    elif name == 'hexagonrpc':
        b.meson(name, s, ['-Dhexagonrpcd_verbose=false'])
        if b.libdir != 'lib':
            units = b.stage / 'usr' / b.libdir / 'systemd/system'
            for unit in units.glob('*.service'):
                b.put(unit, '/usr/lib/systemd/system/' + unit.name)
                unit.unlink()
    elif name == 'libssc':
        b.meson(name, s)
    elif name == 'sensors':
        b.meson(name, s, ['-Dssc-support=enabled', '-Dtests=false', '-Dgtk_doc=false',
                          '-Dsystemdsystemunitdir=/usr/lib/systemd/system',
                          '-Dudevrulesdir=/usr/lib/udev/rules.d'])
        # pkg-config may prefix data directories with the target SDK root.
        # Policy files must be installed in the running system's data tree.
        b.put(s / 'data/net.hadess.SensorProxy.policy',
              '/usr/share/polkit-1/actions/net.hadess.SensorProxy.policy')
        b.write('/etc/udev/rules.d/99-vermeer-sensors.rules',
                'ACTION!="remove", SUBSYSTEM=="misc", KERNEL=="fastrpc-adsp", '
                'ENV{IIO_SENSOR_PROXY_TYPE}="ssc-accel ssc-light ssc-compass ssc-proximity", '
                'ENV{ACCEL_MOUNT_MATRIX}="-1, 0, 0; 0, -1, 0; 0, 0, 1", '
                'ENV{SSC_LIGHT_SENSOR_TYPE}="ambient_light_back"\n')
        b.write('/usr/lib/sysusers.d/vermeer-fastrpc.conf', 'u fastrpc - "FastRPC services" /var/lib/hexagonrpcd\n')
        b.write('/usr/lib/tmpfiles.d/vermeer-fastrpc.conf', 'd /var/lib/hexagonrpcd 0750 fastrpc fastrpc -\n')
        b.write('/etc/udev/rules.d/98-vermeer-fastrpc-access.rules',
                'SUBSYSTEM=="misc", KERNEL=="fastrpc-adsp", GROUP="fastrpc", MODE="0660"\n')
        if systemd(b):
            for domain, extra in (('rootpd', ''), ('sensorspd', ' -s')):
                after = ' hexagonrpcd-adsp-rootpd.service' if extra else ''
                b.write('/etc/systemd/system/hexagonrpcd-adsp-' + domain + '.service',
                        '[Unit]\nDescription=Vermeer FastRPC ' + domain + '\n'
                        'After=local-fs.target dev-fastrpc\\x2dadsp.device' + after + '\n'
                        'BindsTo=dev-fastrpc\\x2dadsp.device\n'
                        'ConditionPathExists=/usr/share/qcom/sm8550/Xiaomi/vermeer/dsp/adsp\n'
                        '[Service]\nUser=fastrpc\nGroup=fastrpc\nExecStart=/usr/bin/hexagonrpcd '
                        '-f /dev/fastrpc-adsp -d adsp' + extra +
                        ' -R /usr/share/qcom/sm8550/Xiaomi/vermeer\nRestart=no\n')
            rule = b.stage / 'etc/udev/rules.d/99-vermeer-sensors.rules'
            rule.write_text(rule.read_text().rstrip() + ', TAG+="systemd", '
                            'ENV{SYSTEMD_WANTS}+="hexagonrpcd-adsp-rootpd.service hexagonrpcd-adsp-sensorspd.service iio-sensor-proxy.service"\n')
            b.write('/etc/systemd/system/iio-sensor-proxy.service.d/vermeer.conf',
                    '[Unit]\nWants=hexagonrpcd-adsp-sensorspd.service\nAfter=hexagonrpcd-adsp-sensorspd.service\n'
                    'StartLimitIntervalSec=0\n[Service]\nRestart=always\nRestartSec=2\n')
    elif name == 'libcamera':
        b.meson(name, s, ['--auto-features=disabled', '-Dwerror=false', '-Dpipelines=simple',
                          '-Dipas=simple', '-Dsoftisp-gpu=disabled', '-Dcam=enabled', '-Dtest=false'])
    elif name == 'pipewire-camera':
        # Install only the matching SPA plugin; keep the distribution's audio stack.
        dest = b.work / name
        reconfigure = ['--reconfigure'] if (dest / 'meson-private/coredata.dat').exists() else []
        run(b, ['meson', 'setup', dest, s, '--cross-file', b.cross, *reconfigure,
                '--buildtype=release', '--wrap-mode=nofallback', '--auto-features=disabled',
                '-Dlibcamera=enabled', '-Dtests=disabled', '-Dexamples=disabled',
                '-Ddbus=disabled', '-Dflatpak=disabled', '-Dpipewire-alsa=disabled',
                '-Dpipewire-jack=disabled', '-Dpipewire-v4l2=disabled',
                '-Dsystemd-user-service=disabled', '-Dsession-managers=[]'])
        run(b, ['ninja', '-C', dest, '-j', b.jobs, 'spa/plugins/libcamera/libspa-libcamera.so'])
        b.put(dest / 'spa/plugins/libcamera/libspa-libcamera.so',
              '/usr/local/lib/spa-0.2/libcamera/libspa-libcamera.so')
    elif name == 'camera':
        b.put(s / 'compat/vermeer-camera-compat.py', '/usr/local/bin/vermeer-camera-compat', 0o755)
        b.put(s / 'compat/compat.json', '/etc/vermeer-camera/compat.json')
        b.put(s / 'compat/90-vermeer-webcams.conf', '/etc/modprobe.d/90-vermeer-webcams.conf')
        b.write('/etc/modules-load.d/vermeer-camera.conf', 'v4l2loopback\n')
        b.put(s / 'integration/51-vermeer-camera.conf', '/etc/wireplumber/wireplumber.conf.d/51-vermeer-camera.conf')
        b.put(s / 'integration/70-vermeer-camera.rules', '/etc/udev/rules.d/70-vermeer-camera.rules')
        tree(b, s / 'tuning/simple', '/usr/share/libcamera/ipa/simple')
        b.write('/etc/libcamera/configuration.yaml',
                'version: 1\nconfiguration:\n  software_isp:\n    mode: cpu\n    threads: 2\n    preview_max_pixels: 12582912\n')
        if systemd(b):
            b.put(s / 'compat/vermeer-camera-compat.service', '/etc/systemd/user/vermeer-camera-compat.service')
            b.write('/etc/systemd/user/wireplumber.service.d/60-vermeer-camera.conf',
                    '[Service]\nEnvironment=SPA_PLUGIN_DIR=/usr/local/lib/spa-0.2:/usr/' + b.libdir + '/spa-0.2\n')
    elif name == 'qcbor':
        cmake(b, name, s, ['-DBUILD_SHARED_LIBS=OFF'])
    elif name == 'plasma-camera':
        options = ['-DBUILD_TESTING=OFF']
        if b.c.get('qt_host_path'):
            options.append('-DQT_HOST_PATH=' + b.c['qt_host_path'])
        cmake(b, name, s, options, '/usr/local')
    elif name == 'qcomtee':
        cmake(b, name, s, ['-DBUILD_SHARED_LIBS=OFF',
              '-DQCBOR_INCLUDE_DIR=' + str(b.sdk / 'usr/include'),
              '-DQCBOR_LIBRARY=' + str(b.sdk / 'usr' / b.libdir / 'libqcbor.a')])
    elif name == 'qtee-supplicant':
        # Upstream Makefile expects lib/ even on lib64 targets; provide an isolated prefix.
        prefix = b.work / 'qtee-deps'
        (prefix / 'lib').mkdir(parents=True, exist_ok=True)
        if not (prefix / 'include').exists():
            (prefix / 'include').symlink_to(b.sdk / 'usr/include', target_is_directory=True)
        for lib in ('libqcomtee.a', 'libqcbor.a'):
            shutil.copy2(b.sdk / 'usr' / b.libdir / lib, prefix / 'lib' / lib)
        run(b, ['make', '-C', s, '-j', b.jobs, 'CC=' + b.cc,
                'QCOMTEE_PREFIX=' + str(prefix), 'CFLAGS=' + b.env['CFLAGS'], 'LDFLAGS=' + b.env['LDFLAGS']])
        b.put(s / 'qsee-supplicant', '/usr/local/libexec/vermeer-qtee-storage', 0o755)
    elif name == 'fingerprint-backend':
        run(b, ['make', '-C', s, 'install-native', 'CC=' + b.cc,
                'CFLAGS=' + b.env['CFLAGS'], 'LDFLAGS=' + b.env['LDFLAGS'],
                'DESTDIR=' + str(b.stage), 'PREFIX=/usr', 'LIBDIR=/usr/' + b.libdir])
    elif name == 'libfprint':
        b.meson(name, s, ['-Ddrivers=goodixvermeer', '-Dintrospection=false',
                          '-Ddoc=false', '-Dinstalled-tests=false', '-Dgtk-examples=false'])
    elif name == 'fingerprint-ui':
        # Qt's host tools (moc/qmlcachegen/scanner) must match the target Qt release.
        extra = []
        if b.c.get('qt_host_path'):
            extra.append('-DQT_HOST_PATH=' + b.c['qt_host_path'])
        cmake(b, name, s / 'tools/desktop', extra, '/usr/local')
    elif name == 'fingerprint':
        for source, dest in (
            ('org.vermeer.Fingerprint.Illumination.conf', '/etc/dbus-1/system.d/org.vermeer.Fingerprint.Illumination.conf'),
            ('org.vermeer.Fingerprint.desktop', '/usr/share/applications/org.vermeer.Fingerprint.desktop'),
            ('vermeer-fingerprint-ui-autostart.desktop', '/etc/xdg/autostart/vermeer-fingerprint-ui.desktop')):
            b.put(s / 'packaging' / source, dest)
        if systemd(b):
            b.put(s / 'packaging/systemd/vermeer-qtee-storage.service', '/etc/systemd/system/vermeer-qtee-storage.service')
            text = (s / 'packaging/systemd/fprintd-vermeer.conf').read_text()
            text = text.replace('Environment=LD_LIBRARY_PATH=/usr/local/lib/vermeer-fingerprint\n', '')
            b.write('/etc/systemd/system/fprintd.service.d/vermeer.conf', text)
    elif name == 'vaapi':
        b.meson(name, s, ['-Dgpu_copy=disabled', '-Dcdsp_vpp=disabled', '-Dvulkan_vpp=disabled',
                          '-Dv4l2_symlink=false', '-Dtests=false'])
        b.write('/etc/modules-load.d/vermeer-video.conf', 'qcom_iris\n')
    elif name in ('libgbinder', 'libglibutil'):
        flags = ['CC=' + b.cc, 'AR=' + b.prefix + 'ar', 'STRIP=' + b.prefix + 'strip',
                 'CFLAGS=' + b.env['CFLAGS'], 'LDFLAGS=' + b.env['LDFLAGS'],
                 'LIBDIR=usr/' + b.libdir]
        run(b, ['make', '-C', s, '-j', b.jobs, 'release', 'pkgconfig', *flags])
        run(b, ['make', '-C', s, 'install-dev', 'DESTDIR=' + str(b.stage), *flags])
    elif name == 'waydroid':
        # Android libraries are Bionic, independent of the native glibc/musl selection.
        tree(b, s / 'waydroid/codec2/overlay', '/usr/local/share/vermeer-waydroid/waydroid/codec2/overlay')
        tree(b, s / 'waydroid/camera/overlay', '/usr/local/share/vermeer-waydroid/waydroid/camera/overlay')
        for path in ('install-codec2.py', 'SHA256SUMS', 'codec2.properties'):
            b.put(s / 'waydroid' / path, '/usr/local/share/vermeer-waydroid/waydroid/' + path)
        for path in ('README.md', '52_waydroid.nft', 'vermeer-minigbm.rc'):
            b.put(s / 'waydroid' / path, '/usr/local/share/vermeer-waydroid/' + path)
        tree(b, s / 'waydroid/codec2/LICENSES', '/usr/share/doc/vermeer-bsp/licenses/waydroid-codec2')
        for source, dest in [('sensors/LICENSE', 'sensors.LICENSE'), ('camera/NOTICE', 'camera.NOTICE'),
                             ('LICENSE.minigbm', 'minigbm.LICENSE')]:
            b.put(s / 'waydroid' / source, '/usr/share/doc/vermeer-bsp/licenses/waydroid/' + dest)
        b.put(s / 'waydroid/prebuilt/android13-arm64/libminigbm_gralloc_gbm_mesa.so',
              '/usr/local/share/vermeer-waydroid/libminigbm_gralloc_gbm_mesa.so')
        b.put(ROOT / 'waydroid-images.lock', '/usr/local/share/vermeer-waydroid/images.lock', 0o644)
        b.put(ROOT / 'scripts/setup-waydroid.py', '/usr/local/sbin/vermeer-waydroid-setup', 0o755)
        if (s / 'waydroid/sensors').exists():
            bridge = s / 'waydroid/sensors'
            flags = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'libgbinder',
                    'libglibutil', 'gio-unix-2.0', 'libssc', 'wayland-client'], env=b.env, text=True).split()
            dest = b.work / 'vermeer-waydroid-sensord'
            run(b, [b.cxx, *b.flags, '-std=c++17', '-O2', bridge / 'service.cpp',
                    bridge / 'Sensors.cpp', '-o', dest, *flags])
            b.put(dest, '/usr/local/libexec/vermeer-waydroid-sensord', 0o755)
            if systemd(b):
                b.put(bridge / 'waydroid-sensord', '/usr/local/bin/waydroid-sensord', 0o755)
                b.put(bridge / 'vermeer-waydroid-sensors.service', '/etc/systemd/system/vermeer-waydroid-sensors.service')
        else:
            raise ValueError('Pinned userspace source lacks the native Waydroid sensor bridge')
    else:
        raise ValueError('Missing recipe: ' + name)
