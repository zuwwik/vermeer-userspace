#!/usr/bin/env python3
from pathlib import Path
import concurrent.futures
import os
import hashlib
import json
import subprocess
import tarfile

import argparse
p = argparse.ArgumentParser(description="Build the pinned Android 13 Vermeer camera provider")
p.add_argument('--source', type=Path, required=True, help='Patched hardware/interfaces tree')
p.add_argument('--output', type=Path, required=True)
p.add_argument('--vndk-include', type=Path, required=True)
p.add_argument('--ndk', type=Path, required=True)
p.add_argument('--android-libs', type=Path, required=True)
p.add_argument('--hidl-headers', type=Path, required=True)
p.add_argument('--jobs', type=int, default=4)
a = p.parse_args()
base = Path(__file__).resolve().parent
lock = json.loads((base / 'source.lock').read_text())
revision = subprocess.check_output(['git', '-C', str(a.source.resolve()), 'rev-parse', 'HEAD'], text=True).strip()
if revision != lock['revision']:
    p.error('hardware/interfaces revision differs from source.lock')
src = a.source.resolve() / 'camera'
out = a.output.resolve()
out.mkdir(parents=True, exist_ok=True)
libs = a.android_libs.resolve()
vndk = a.vndk_include.resolve()
toolchain = a.ndk.resolve() / 'toolchains/llvm/prebuilt/linux-x86_64'
cxx = toolchain / 'bin/aarch64-linux-android33-clang++'
includes = [
    a.hidl_headers.resolve(),
    base / 'private-include',
    src / 'common/1.0/default/include',
    vndk / 'hardware/libhardware/include',
    vndk / 'system/core/libcutils/include',
    vndk / 'system/core/libutils/include',
    vndk / 'system/core/libsystem/include',
    vndk / 'system/core/libsync/include',
    vndk / 'system/logging/liblog/include',
    vndk / 'system/logging/liblog/include_vndk',
    vndk / 'system/core/liblog/include',
    vndk / 'system/libhidl/base/include',
    vndk / 'system/libhidl/transport/include',
    vndk / 'system/libhwbinder/include',
    vndk / 'system/libfmq/include',
    vndk / 'system/libfmq/base',
    vndk / 'system/libbase/include',
    vndk / 'system/media/camera/include',
    vndk / 'frameworks/native/libs/binder/include',
    vndk / 'frameworks/native/libs/nativebase/include',
    vndk / 'frameworks/native/libs/nativewindow/include',
    vndk / 'frameworks/native/libs/gralloc/types/include',
    vndk / 'external/libyuv/files/include',
    vndk / 'external/libjpeg-turbo',
    vndk / 'external/libexif',
    vndk / 'external/tinyxml2',
]
for version in ['3.2', '3.3', '3.4', '3.5', '3.6']:
    includes += [src / 'device' / version / 'default',
                 src / 'device' / version / 'default/include']
    includes += sorted((src / 'device' / version / 'default/include').glob('*'))
for p in vndk.glob('generated-headers/**/gen'):
    if 'bionic' in p.parts:
        continue
    includes += [p, p / 'include']
flags = ['-std=c++17', '-fPIC', '-O2', '-g', '-DNDEBUG', '-fno-rtti',
         '-ffunction-sections', '-fdata-sections', '-D_GNU_SOURCE',
         '-D__ANDROID_VNDK__', '-DANDROID_API_LEVEL=33',
         '-Wall', '-Wextra', '-Wno-unused-parameter', '-Wno-deprecated-declarations',
         '-nostdinc++', '-isystem', str(vndk / 'external/libcxx/include'),
         '-isystem', str(vndk / 'external/libcxxabi/include')]
sources = [src / 'provider/2.7/default/external-service.cpp',
           src / 'provider/2.7/default/ExternalCameraProviderImpl_2_7.cpp',
           src / 'device/3.2/default/convert.cpp']
for ver in ['3.4', '3.5', '3.6']:
    sources += sorted((src / 'device' / ver / 'default').glob('External*.cpp'))
sources += [src / 'common/1.0/default' / name for name in
            ['CameraMetadata.cpp', 'VendorTagDescriptor.cpp', 'HandleImporter.cpp', 'Exif.cpp']]

def compile_one(source):
    relative = source.relative_to(src)
    obj = out / (str(relative).replace('/', '_') + '.o')
    dep = obj.with_suffix('.d')
    # The versioned session headers share basenames; use this source's version first.
    local = [source.parent]
    if str(relative).startswith('device/'):
        local += sorted((source.parent / 'include').glob('*'))
    local += includes
    command = [str(cxx), *flags]
    for p in local:
        if p.is_dir():
            command += ['-I', str(p)]
    command += ['-MD', '-MF', str(dep), '-c', str(source), '-o', str(obj)]
    key = obj.with_suffix('.command.json')
    if obj.exists() and dep.exists() and key.exists() and json.loads(key.read_text()) == command:
        dependencies = dep.read_text().replace('\\\n', '').split(':', 1)[1].split()
        if all(Path(d).exists() and Path(d).stat().st_mtime_ns <= obj.stat().st_mtime_ns
               for d in dependencies):
            print(json.dumps({'source':str(relative), 'status':0, 'cached':True}), flush=True)
            return command, obj, 0
    result = subprocess.run(command, capture_output=True, text=True)
    obj.with_suffix('.log').write_text(result.stdout + result.stderr)
    if result.returncode == 0:
        key.write_text(json.dumps(command))
    print(json.dumps({'source':str(relative), 'status':result.returncode,
                      'log':(result.stdout + result.stderr)[-2500:]}), flush=True)
    return command, obj, result.returncode

with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
    results = list(pool.map(compile_one, sources))
(out / 'compile_commands.json').write_text(json.dumps([
    dict(directory=str(base), arguments=command, file=str(source))
    for source, (command, obj, status) in zip(sources, results)], indent=2))
assert all(status == 0 for _, _, status in results), 'Inspect compiler logs'
output = out / 'android.hardware.camera.provider@2.7-external-service'
names = [p.name[3:-3] for p in libs.glob('*.so')
         if p.name.startswith('lib') and p.name not in ['libc++.so']]
interfaces = [p for p in libs.glob('android.hardware.camera.*@*.so')]
interfaces += [p for p in libs.glob('android.hardware.graphics.mapper@*.so')]
interfaces += [p for p in libs.glob('android.hardware.graphics.common@*.so')]
interfaces += [p for p in libs.glob('android.hidl.*@*.so')]
link = [str(cxx), '-nostdlib++', '-Wl,--gc-sections', '-Wl,--as-needed', '-Wl,--allow-shlib-undefined',
        '-Wl,-z,relro,-z,now', *[str(obj) for _, obj, _ in results],
        '-L', str(libs), *['-l'+n for n in names], *[str(p) for p in interfaces],
        '-lc++', '-latomic', '-o', str(output)]
r = subprocess.run(link, capture_output=True, text=True)
(out / 'link-command.json').write_text(json.dumps(link, indent=2))
(out / 'link.log').write_text(r.stdout + r.stderr)
print(r.stdout + r.stderr)
assert r.returncode == 0, 'Link failed'
print(json.dumps({'binary':str(output),'sha256':hashlib.sha256(output.read_bytes()).hexdigest()}))
