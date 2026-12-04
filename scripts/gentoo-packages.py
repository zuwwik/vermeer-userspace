#!/usr/bin/env python3
"""Wrap component archives in a local Portage overlay, preserving package ownership."""
import argparse
import json
from pathlib import Path
import shutil
from recipes import RECIPES

PACKAGES = {
    'libcamera': ('media-libs/libcamera', '0.7.2-r1', '0/0.7.2'),
    'libfprint': ('sys-auth/libfprint', '1.94.100-r3', '2'),
    'sensors': ('sys-apps/iio-sensor-proxy', '3.9-r3', '0'),
    'audio': ('sys-apps/vermeer-audio', '0.1-r1', '0'),
    'camera': ('sys-apps/vermeer-camera', '0.1-r1', '0'),
    'controls': ('sys-apps/vermeer-controls', '0.1-r1', '0'),
    'fingerprint': ('sys-apps/vermeer-fingerprint', '0.1-r1', '0'),
    'fingerprint-ui': ('sys-apps/vermeer-fingerprint-ui', '0.1-r1', '0'),
    'vaapi': ('media-libs/qcom-va-driver', '1.1.1-r1', '0'),
    'libgbinder': ('dev-libs/gbinder', '1.1.54-r1', '0'),
    'libglibutil': ('dev-libs/libglibutil', '1.0.83-r1', '0'),
    'libssc': ('dev-libs/libssc', '0.4.4-r1', '0'),
    'hexagonrpc': ('sys-apps/hexagonrpc', '0.5.0-r1', '0'),
    'qcbor': ('dev-libs/vermeer-qcbor', '0.1', '0'),
    'qcomtee': ('dev-libs/vermeer-qcomtee', '0.1-r1', '0'),
}
BASE_DEPENDENCIES = {
    'audio': ['media-libs/alsa-ucm-conf', 'media-video/pipewire', 'media-video/wireplumber'],
    'hexagonrpc': ['dev-libs/glib:2', 'net-libs/libqrtr-glib'],
    'libcamera': ['dev-libs/libyaml', 'dev-libs/libevent', 'virtual/libudev', 'media-libs/libjpeg-turbo', 'media-libs/tiff', 'net-libs/gnutls'],
    'libfprint': ['dev-libs/glib:2', 'dev-libs/libgusb', 'dev-libs/libgudev'],
    'sensors': ['dev-libs/glib:2', 'dev-libs/libgudev', 'sys-auth/polkit'],
    'libssc': ['dev-libs/glib:2', 'net-libs/libqrtr-glib', 'dev-libs/protobuf-c'],
    'libgbinder': ['dev-libs/glib:2'], 'libglibutil': ['dev-libs/glib:2'],
    'vaapi': ['media-libs/libva', 'x11-libs/libdrm'],
    'camera': ['dev-python/pygobject', 'media-libs/gstreamer[introspection]',
               'media-libs/gst-plugins-base', 'media-libs/gst-plugins-good',
               'media-video/pipewire[gstreamer]', 'media-video/wireplumber'],
    'plasma-camera': ['dev-qt/qtbase:6', 'dev-qt/qtdeclarative:6', 'dev-qt/qtsensors:6',
                      'dev-qt/qtmultimedia:6', 'media-gfx/exiv2', 'kde-frameworks/kirigami:6',
                      'kde-frameworks/kconfig:6', 'kde-frameworks/ki18n:6',
                      'kde-frameworks/kcoreaddons:6'],
    'pipewire-camera': ['media-video/pipewire'],
    'fingerprint-ui': ['dev-qt/qtbase:6', 'dev-qt/qtdeclarative:6', 'dev-qt/qtwayland:6'],
    'fingerprint': ['sys-auth/fprintd'],
    'kde-controls': ['dev-python/pygobject', 'kde-plasma/libkscreen:6'],
    'waydroid': ['app-containers/waydroid', 'dev-libs/wayland', 'dev-libs/glib:2'],
}


def package(name):
    return PACKAGES.get(name, ('sys-apps/vermeer-' + name, '0.1', '0'))


def generate(bundle):
    bundle = bundle.resolve()
    manifest = json.loads((bundle / 'manifest.json').read_text())
    components = manifest['components']
    overlay = bundle / 'packages/gentoo-overlay'
    dist = bundle / 'packages/gentoo-distfiles'
    for path in (overlay, dist):
        if path.is_symlink():
            raise ValueError('Generated package directory must not be a symlink: ' + str(path))
        if path.exists():
            shutil.rmtree(path)
    (overlay / 'profiles').mkdir(parents=True, exist_ok=True)
    (overlay / 'metadata').mkdir(exist_ok=True)
    dist.mkdir(exist_ok=True)
    (overlay / 'profiles/repo_name').write_text('vermeer\n')
    (overlay / 'metadata/layout.conf').write_text('masters = gentoo\nthin-manifests = true\n')
    variant = manifest['libc'] + '-' + manifest['init']
    for name in components:
        atom, version, slot = package(name)
        category, pn = atom.split('/')
        directory = overlay / atom
        directory.mkdir(parents=True, exist_ok=True)
        archive = pn + '-' + version + '-aarch64-' + variant + '.tar.xz'
        shutil.copy2(bundle / 'packages' / (name + '.tar.xz'), dist / archive)
        dependencies = [package(dep)[0] for dep in RECIPES[name]['depends']]
        dependencies += BASE_DEPENDENCIES.get(name, [])
        content = f'''# Generated from this bundle's manifest. No remote binary download.
EAPI=8
PYTHON_COMPAT=( python3_{{12..14}} )
inherit python-any-r1 udev
DESCRIPTION="Vermeer hardware component: {name}"
HOMEPAGE="https://github.com/zuwwik/vermeer-userspace"
SRC_URI="{archive}"
LICENSE="MIT BSD BSD-2 BSD-3 Apache-2.0 GPL-2 GPL-2+ GPL-3 LGPL-2.1+ CC0-1.0 CC-BY-4.0 CC-BY-SA-4.0"
SLOT="{slot}"
KEYWORDS="~arm64"
RESTRICT="fetch strip"
BDEPEND="${{PYTHON_DEPS}}"
RDEPEND="{' '.join(dependencies)}"
S="${{WORKDIR}}"
pkg_nofetch() {{
    einfo "Copy {archive} from your verified local build into DISTDIR."
}}
src_prepare() {{
    default
    "${{PYTHON}}" - <<-'PY' || die "BSP validation failed"
	import hashlib, json, os, pathlib
	m = json.loads(pathlib.Path('manifest.json').read_text())
	assert m['arch'] == 'aarch64' and m['libc'] == '{manifest['libc']}' and m['init'] == '{manifest['init']}'
	for f in m['files']:
	    p = pathlib.PurePosixPath(f['path'])
	    assert not p.is_absolute() and '..' not in p.parts
	    x = pathlib.Path('rootfs') / p
	    if 'symlink' in f:
	        assert x.is_symlink() and os.readlink(x) == f['symlink']
	    else:
	        assert not x.is_symlink() and hashlib.sha256(x.read_bytes()).hexdigest() == f['sha256']
	PY
}}
src_install() {{
    cp -a rootfs/. "${{ED}}/" || die
    if [[ -d ${{ED}}/usr/share/doc/vermeer-bsp ]]; then
        dodoc -r "${{ED}}/usr/share/doc/vermeer-bsp/."
        rm -r "${{ED}}/usr/share/doc/vermeer-bsp" || die
    fi
    newdoc manifest.json {pn}-manifest.json
}}
pkg_postinst() {{ udev_reload; }}
pkg_postrm() {{ udev_reload; }}
'''
        # The target's libc must also match, not only the archive's own metadata.
        content += f'''pkg_pretend() {{
    case ${{CHOST}} in
        aarch64*-musl*) vermeer_target_libc=musl ;;
        aarch64*-gnu*) vermeer_target_libc=glibc ;;
        *) die "This package requires an AArch64 Linux target" ;;
    esac
    [[ ${{vermeer_target_libc}} == {manifest['libc']} ]] || die "BSP libc mismatch"
}}
'''
        (directory / (pn + '-' + version + '.ebuild')).write_text(content)
    meta = overlay / 'sys-apps/vermeer-bsp'
    meta.mkdir(parents=True, exist_ok=True)
    dependencies = ' '.join('=' + package(n)[0] + '-' + package(n)[1] for n in components)
    (meta / 'vermeer-bsp-0.1.ebuild').write_text(f'''EAPI=8
DESCRIPTION="Vermeer locally built hardware support components"
HOMEPAGE="https://github.com/zuwwik/vermeer-userspace"
LICENSE="MIT"
SLOT="0"
KEYWORDS="~arm64"
RDEPEND="{dependencies}"
S="${{WORKDIR}}"
src_install() {{ :; }}
''')
    atoms = ['=' + package(name)[0] + '-' + package(name)[1] + '::vermeer' for name in components]
    (bundle / 'packages/gentoo-atoms.json').write_text(json.dumps(atoms, indent=2) + '\n')
    print('Portage overlay:', overlay)
    print('Local distfiles:', dist)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('bundle', type=Path)
    generate(p.parse_args().bundle)
