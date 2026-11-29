#!/usr/bin/env python3
"""Build the Android 13 Waydroid minigbm core with its native MSM backend."""
import argparse
import concurrent.futures
import hashlib
from pathlib import Path
import subprocess

MINIGBM_REVISION = "e5a7769a4892cd1b6c61c56a8bedfc9b93584704"
SONAME = "libminigbm_gralloc_gbm_mesa.so"
SOURCES = (
    "amdgpu.c", "drv.c", "drv_array_helpers.c", "drv_helpers.c", "dumb_driver.c",
    "i915.c", "mediatek.c", "msm.c", "rockchip.c", "vc4.c", "virtgpu.c",
    "virtgpu_cross_domain.c", "virtgpu_virgl.c",
    "cros_gralloc/cros_gralloc_buffer.cc", "cros_gralloc/cros_gralloc_helpers.cc",
    "cros_gralloc/cros_gralloc_driver.cc",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("source", "ndk", "vndk-include", "drm-include", "android-libs", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    src = args.source.resolve()
    revision = subprocess.check_output(
        ["git", "-C", str(src), "rev-parse", "HEAD"], text=True).strip()
    if revision != MINIGBM_REVISION:
        parser.error("minigbm revision differs from the validated vendor ABI")
    if subprocess.check_output(["git", "-C", str(src), "status", "--porcelain"]):
        parser.error("use a clean minigbm source checkout")
    ndk = args.ndk.resolve()
    if "25.2.9519653" not in (ndk / "source.properties").read_text():
        parser.error("use Android NDK r25c (25.2.9519653)")
    toolchain = ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin"
    cc = toolchain / "aarch64-linux-android33-clang"
    cxx = toolchain / "aarch64-linux-android33-clang++"
    vndk = args.vndk_include.resolve()
    libs = args.android_libs.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    includes = [
        src, src / "cros_gralloc", args.drm_include.resolve(),
        vndk / "hardware/libhardware/include",
        vndk / "system/core/libcutils/include",
        vndk / "system/core/libsystem/include",
        vndk / "system/logging/liblog/include_vndk",
        vndk / "system/core/libsync/include",
        vndk / "system/core/libutils/include",
        vndk / "frameworks/native/libs/nativebase/include",
        vndk / "frameworks/native/libs/nativewindow/include",
    ]
    for path in includes:
        if not path.is_dir():
            parser.error("missing include directory: " + str(path))
    for name in ("libc++", "libcutils", "libdrm", "libsync", "libnativewindow", "liblog"):
        if not (libs / (name + ".so")).is_file():
            parser.error("missing Android ARM64 link library: " + name)
    flags = [
        "-fPIC", "-O2", "-D_GNU_SOURCE=1", "-D_FILE_OFFSET_BITS=64",
        "-DANDROID_API_LEVEL=33", "-DDRV_MSM", "-DQCOM_DISABLE_COMPRESSED_NV12",
        "-Wall", "-Wextra", "-Wno-unused-parameter", "-fno-strict-aliasing",
        "-fstack-protector-strong", "-ffile-prefix-map=" + str(src) + "=minigbm",
    ]
    for path in includes:
        flags += ["-I", str(path)]
    cpp = [
        "-std=c++17", "-nostdinc++", "-isystem", str(vndk / "external/libcxx/include"),
        "-isystem", str(vndk / "external/libcxxabi/include"),
    ]

    def compile_one(name):
        obj = output / (name.replace("/", "_") + ".o")
        cplusplus = name.endswith(".cc")
        subprocess.run([
            str(cxx if cplusplus else cc), *flags,
            *(cpp if cplusplus else ["-std=gnu11"]), "-c", str(src / name),
            "-o", str(obj),
        ], check=True)
        return str(obj)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        objects = list(pool.map(compile_one, SOURCES))
    library = output / SONAME
    subprocess.run([
        str(cxx), "-shared", "-nostdlib++", "-Wl,-soname," + SONAME,
        "-Wl,-z,relro,-z,now", "-Wl,--no-undefined", "-Wl,--build-id=sha1",
        *objects, "-L" + str(libs), "-lc++", "-lcutils", "-ldrm", "-lsync",
        "-lnativewindow", "-llog", "-ldl", "-o", str(library),
    ], check=True)
    subprocess.run([str(toolchain / "llvm-strip"), "--strip-unneeded", str(library)], check=True)
    print(hashlib.sha256(library.read_bytes()).hexdigest(), library.name)


if __name__ == "__main__":
    main()
