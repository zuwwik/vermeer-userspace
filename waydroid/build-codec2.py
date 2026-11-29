#!/usr/bin/env python3
"""Build the Android 13 V4L2 Codec2 common and component libraries."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("source", "frameworks-av", "libchrome", "hidl-headers", "vndk-include", "ndk", "output", "codec2-libs"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--android-libs", type=Path, action="append", required=True)
    args = parser.parse_args()
    base = args.output.resolve()
    source = args.source.resolve()
    av = args.frameworks_av.resolve()
    vndk = args.vndk_include.resolve()
    toolchain = args.ndk.resolve() / "toolchains/llvm/prebuilt/linux-x86_64"
    output = base
    output.mkdir(parents=True, exist_ok=True)
    lock = json.loads((Path(__file__).parent / "codec2/sources.lock").read_text())
    for directory, name in [(source, "v4l2_codec2"), (av, "frameworks_av"), (args.libchrome, "libchrome")]:
        revision = subprocess.check_output(["git", "-C", str(directory), "rev-parse", "HEAD"], text=True).strip()
        if revision != lock[name]["revision"]:
            parser.error("source revision differs from sources.lock: " + name)
    if lock["ndk"] not in (args.ndk / "source.properties").read_text():
        parser.error("use Android NDK r25c (25.2.9519653)")
    includes = [source / p / 'include' for p in ['common', 'components', 'plugin_store']]
    includes += [args.hidl_headers.resolve(), args.libchrome.resolve(), av / 'media/codec2/core/include',
                 av / 'media/codec2/vndk/include', av / 'media/codec2/vndk/internal',
                 av / 'media/codec2/components/base/include', av / 'media/codec2/sfplugin/utils',
                 av / 'media/codec2/hidl/1.0/utils/include',
                 av / 'media/codec2/hidl/1.1/utils/include',
                 av / 'media/codec2/hidl/1.2/utils/include']
    for p in ['hardware/libhardware/include', 'system/core/libcutils/include',
              'system/core/libutils/include', 'system/core/libsystem/include',
              'system/core/libsync/include', 'system/logging/liblog/include',
              'system/logging/liblog/include_vndk', 'system/core/liblog/include',
              'system/libhidl/base/include', 'system/libhidl/transport/include',
              'system/libhwbinder/include', 'system/libfmq/include', 'system/libfmq/base',
              'system/libbase/include', 'frameworks/native/libs/binder/include',
              'frameworks/native/libs/nativebase/include', 'frameworks/native/libs/nativewindow/include',
              'frameworks/native/libs/ui/include', 'frameworks/native/libs/gralloc/types/include',
              'frameworks/av/media/libstagefright/foundation/include',
              'frameworks/av/media/libstagefright/include', 'frameworks/av/media/libmedia/include',
              'system/media/audio/include', 'external/libyuv/files/include',
              'frameworks/native/libs/arect/include', 'frameworks/native/libs/math/include',
              'external/googletest/googletest/include', 'frameworks/native/headers/media_plugin']:
        includes.append(vndk / p)
    for p in vndk.glob('generated-headers/**/gen'):
        if 'bionic' not in p.parts:
            includes.extend([p, p / 'include'])
    flags = ['-std=c++17', '-fno-rtti', '-fPIC', '-O2', '-DNDEBUG', '-DANDROID',
             '-D__ANDROID_VNDK__', '-DANDROID_API_LEVEL=33', '-D_GNU_SOURCE',
             '-ffile-prefix-map=' + str(source) + '=v4l2_codec2',
             '-ffile-prefix-map=' + str(av) + '=frameworks/av',
             '-ffile-prefix-map=' + str(base) + '=build',
             '-Wall', '-Wextra', '-Wno-unused-parameter', '-Wno-deprecated-declarations',
             '-nostdinc++', '-isystem', str(vndk / 'external/libcxx/include'),
             '-isystem', str(vndk / 'external/libcxxabi/include')]
    for p in includes:
        if p.is_dir(): flags.extend(['-I', str(p)])

    def compile_one(relative):
        obj = output / (relative.replace("/", "_") + ".o")
        command = [str(toolchain / "bin/aarch64-linux-android33-clang++"), *flags,
                   "-c", str(source / relative), "-o", str(obj)]
        result = subprocess.run(command, capture_output=True, text=True)
        obj.with_suffix(".log").write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(relative + ": " + result.stderr[-4000:])
        return obj

    files = sorted(str(p.relative_to(source)) for directory in ("common", "components")
                   for p in (source / directory).glob("*.cpp"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        objects = list(pool.map(compile_one, files))

    libraries = {
        "common": ["chrome", "cutils", "log", "stagefright_foundation", "ui", "utils",
                   "codec2", "codec2_vndk", "base", "yuv"],
        "components": ["codec2_hidl@1.0", "v4l2_codec2_common", "c2plugin_store", "chrome",
                       "codec2_soft_common", "cutils", "log", "sfplugin_ccodec_utils",
                       "stagefright_bufferqueue_helper", "stagefright_foundation", "ui",
                       "utils", "codec2", "codec2_vndk", "base",
                       "android.hardware.graphics.common@1.0"],
    }
    for name, dependencies in libraries.items():
        target = output / ("libv4l2_codec2_" + name + ".so")
        command = [str(toolchain / "bin/aarch64-linux-android33-clang++"), "-shared",
                   "-nostdlib++", "-Wl,--no-undefined", "-Wl,-soname," + target.name,
                   "-Wl,--build-id=sha1",
                   *[str(p) for p in objects if p.name.startswith(name + "_")],
                   "-o", str(target)]
        for directory in [output, args.codec2_libs.resolve(), *[p.resolve() for p in args.android_libs]]:
            command.append("-L" + str(directory))
        command += ["-Wl,--no-as-needed", *[("-l:" + lib + ".so") if lib.startswith("android.")
                    else "-l" + lib for lib in dependencies], "-lc++"]
        subprocess.run(command, check=True)
        subprocess.run([str(toolchain / "bin/llvm-strip"), "--strip-unneeded", str(target)], check=True)
        print(target)


if __name__ == "__main__":
    main()
