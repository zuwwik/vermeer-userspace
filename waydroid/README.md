# Waydroid media on Vermeer

Checked with the official Android 13 ARM64-only VANILLA `20260927` system
and MAINLINE vendor. These changes preserve the original images and app data.
Back up each configuration file before changing it.

## Codec2 and shared storage

The vendor manifest advertises `android.hardware.media.omx`, but this image
contains no OMX service. `mediaserver` waits for `IOmxStore`; MediaProvider
then fails to start FUSE, leaving shared storage unmounted.

1. Generate `/var/lib/waydroid/overlay/vendor/etc/vintf/manifest.xml` from the
   installed vendor manifest. Remove only the nonexistent OMX HAL; preserve
   every other declaration. Recheck this when upgrading the vendor image.
2. Add `codec2.properties` to `[properties]` in `waydroid.cfg` and regenerate
   `waydroid_base.prop`, or apply the values there as well. Keep the persistent
   configuration because Waydroid regenerates the base file during upgrades.
3. Copy the installed vendor `etc/seccomp_policy/mediaswcodec.policy` into the
   corresponding overlay path and append `sched_setscheduler: 1` if absent.
   Mesa uses it when starting GBM mapper workers. Preserve the existing entries
   and the normal APEX sandbox policy.

`ccodec=4` enables the installed Codec2 components. `c2inputsurface=-1` selects
local GraphicBufferSource; otherwise encoder surface input dereferences a null
OMX surface. No replacement framework library is needed; sandboxing stays enabled.

## Native MSM gralloc

The generic GBM-Mesa backend in this vendor reports one plane for YV12.
GPU import then loses separate chroma offsets; video can appear black or fail
in RenderEngine. The upstream native MSM backend preserves YV12/NV12 layouts.

`prebuilt/android13-arm64/libminigbm_gralloc_gbm_mesa.so` is built from the
unmodified source pinned in `gralloc-source.lock`. Its SONAME and Cros gralloc
interface match the installed allocator and mapper. Only the core library is
replaced; the HAL services remain unchanged. See `LICENSE.minigbm`.

Stop the Waydroid session and container before installing. From the repo root:

```sh
sha256sum -c waydroid/SHA256SUMS
install -Dm644 waydroid/prebuilt/android13-arm64/libminigbm_gralloc_gbm_mesa.so \
    /var/lib/waydroid/overlay/vendor/lib64/libminigbm_gralloc_gbm_mesa.so
install -Dm644 waydroid/vermeer-minigbm.rc \
    /var/lib/waydroid/overlay/system/etc/init/vermeer-minigbm.rc
```

Remove any temporary `debug.renderengine.backend` override and restart the
container and desktop session. The default accelerated Skia RenderEngine and
Mesa freedreno stay enabled. The init fragment sets `MINIGBM_DEBUG=nocompression`
before graphics services start. Keep buffers linear: the older MSM backend's
UBWC layouts have not been validated on Adreno 740.

This binary targets this Android 13 vendor ABI. Rebuild and check compatibility
for other Android or allocator versions. To undo it, stop Waydroid, remove the
two overlay files, restore the previous media configuration, and restart.

### Build

Use Python 3, Git, Android NDK r25c (25.2.9519653), AOSP VNDK 33 ARM64 headers,
and libdrm headers on a Linux x86-64 host. Supply Android ARM64 link libraries
from the matching Waydroid images: libc++, libcutils, libdrm, libsync,
libnativewindow and liblog. These inputs are not redistributed here.
Use VNDK libc++ headers for the platform `std::__1` ABI, not NDK libc++ headers.

```sh
git clone https://github.com/waydroid/android_external_minigbm.git minigbm
git -C minigbm checkout e5a7769a4892cd1b6c61c56a8bedfc9b93584704
python3 waydroid/build-msm-gralloc.py \
    --source minigbm --ndk android-ndk-r25c \
    --vndk-include vndk33/arm64/include --drm-include libdrm-include \
    --android-libs waydroid-arm64-libs --output gralloc-build
```

The script checks the source revision, strips the runtime and maps source
filenames to relative paths. It does not install anything on a device.
`HAS_DMABUF_SYSTEM_HEAP` stays undefined to match the installed generic core's
C++ class layout.

## Verification and limits

On 19 November, YV12/NV12 allocation, Android mapper native-handle import, EGL
sampling and YUV-to-RGB conversion passed at 576x1024, 640x480, 1280x720 and
1920x1080 on freedreno FD740. A real TikTok video displayed; this does not
certify the app against unrelated crashes. A short H.264 screen recording
produced a valid MP4.

The earlier software Codec2 checks covered H.264, HEVC Main, VP8, VP9, AV1
and common audio formats. The current Iris HAL adds hardware H.264 and VP9
Profile 0 decoding and H.264 encoding. Other formats retain their existing
software implementations; the HAL does not advertise HEVC, AV1 or 10-bit output.
Native Linux keeps its independent Iris VA-API H.264, HEVC Main/Main10,
VP9 Profile 0/2 and AV1 8/10-bit support.

On 29 November, Android selected `c2.v4l2.avc.decoder` automatically for a
3840x2160 H.264 stream and returned all 60 frames through a Surface. VP9 Surface
output returned all 82 frames of the 320x240 sample. H.264 encoding passed from
both planar input and an EGL input surface, producing 60-frame bitstreams with
EOS. Five concurrent Android decode/encode cycles passed while Linux VA-API
simultaneously decoded and encoded 540 frames. Both processes held their own
`/dev/video0` and `/dev/video1` descriptors. This verifies shared sessions, not
unlimited aggregate throughput or protected-content playback.

## Iris Codec2 HAL

`codec2/overlay/` contains the tested Android 13 ARM64 overlay. It leaves the
native Linux codec driver available to other processes. Android permits four
decoder and four encoder instances, below the driver's total session limit.
The service starts with class `hal` and retains its seccomp sandbox.

The kernel needs the [Iris drain fix](https://github.com/zuwwik/vermeer-mainline/commit/9ae5fecb0).
SM8550 firmware can acknowledge encoder drain without `HFI_FW_FLAGS_SUCCESS`.
The old check incorrectly put the session into its error state and rejected
`V4L2_ENC_CMD_START` with EBUSY after EOS. Real firmware errors continue through
the common response handler.

The V4L2 patch queries the driver's compressed-buffer size separately for each
profile: this device requires 7,077,888 bytes for H.264 and 14,155,776 for VP9.
It also distinguishes V4L2 memory planes from colour planes for encoder input,
checks memory-to-memory capabilities before probing camera formats, and reports
drain completion after restarting the encoder. Input uses the system DMA heap;
including the BLOB allocator in `c2-poolmask` stalls this HAL.

After backing up the existing overlay, stop the Waydroid user session and
container. From the repository root:

```sh
sha256sum -c waydroid/SHA256SUMS
python3 waydroid/install-codec2.py --dry-run
python3 waydroid/install-codec2.py
```

The installer validates hashes and ELF bounds, updates both property files, and
uses fsync plus atomic replacement for each file. It requires a stopped container
and saves rollback data under `/var/backups/vermeer-codec2-*`. Preserve the camera and sensor bridges,
and the native MSM gralloc above. Restart the container and user session.
Runtime files receive mode `0644`, or `0755` for executables, independently of
the checkout's umask. Android init rejects service files writable by the group.
Do not replace a library while a process has it mapped. To roll back, stop the
session and container, restore the previous versions of these files and
properties, then start Waydroid again.

### Rebuild the HAL

`codec2/sources.lock` records all source revisions and the hash of the supporting
Android libraries. The support archive and original Surface/allocator patches
come from [steam-frame-android](https://github.com/tpmullan/steam-frame-android/tree/b4188a7225f370d18d9190af540c55a7324b14e2/tools/v4l2-codec2).
The common and component libraries are rebuilt for this SM8550 integration.
The source notices are in `codec2/LICENSES/`.

Check out the pinned Android 13 `external/v4l2_codec2`, `frameworks/av` and
`external/libchrome` sources. Apply `codec2/v4l2-codec2.patch` to the first tree.
A full Waydroid LineageOS 20 build can build the service and dependencies with:

```sh
m android.hardware.media.c2@1.0-service-v4l2 libv4l2_codec2_components \
    libc2plugin_store libc2plugin_store_client
```

When rebuilding the framework HIDL libraries, also apply
`codec2/codec2-hidl-surface.patch` in `frameworks/av/media/codec2/hidl/`.
The distributed support libraries already contain this Surface fix.

For the two locally rebuilt libraries, `build-codec2.py` also accepts NDK r25c,
VNDK 33 headers and link libraries from the matching ARM64 Waydroid image.
Generate matching HIDL C++ headers with `hidl-gen -L c++-headers` for
`android.hardware.media.c2@1.0`, `@1.1`, `@1.2` and
`android.hardware.media.bufferpool@1.0`, `@2.0`, using the Android 13
`hardware/interfaces` and `system/libhidl/transport` roots. Then run:

```sh
python3 waydroid/build-codec2.py \
    --source v4l2_codec2 --frameworks-av frameworks-av --libchrome libchrome \
    --hidl-headers hidl-headers --vndk-include vndk33/arm64/include \
    --ndk android-ndk-r25c --codec2-libs support/vendor/lib64 \
    --android-libs waydroid-arm64-libs --output codec2-build
```

Use the generated common/component libraries with the remaining support files
from the pinned archive. These binaries target the tested Android 13 ABI and
are not a drop-in overlay for other Android releases.

The camera bridge supplies physical frames through camera IDs 142/143/144;
rear streams use `mirror: false` in `vermeer-camera`'s compatibility config.
The sensor bridge supplies accelerometer, gyroscope, compass, light and proximity
samples while native `iio-sensor-proxy` continues serving Linux applications.

## Network

Use matching kernel modules and these additions to the working configuration:

```text
CONFIG_IP_ADVANCED_ROUTER=y
CONFIG_IP_MULTIPLE_TABLES=y
CONFIG_IPV6_MULTIPLE_TABLES=y
CONFIG_NETFILTER_XT_MATCH_MARK=m
CONFIG_NETFILTER_XT_MATCH_OWNER=m
```

Multiple tables select `CONFIG_FIB_RULES=y`. Without them Android obtains DHCP
but `ip rule` fails with `Operation not supported`. A bridge address or root
ping does not establish app connectivity.

Preserve the host firewall. Add only bridge-scoped DHCP/DNS, forwarding,
established return traffic and NAT on the active uplink. Avoid duplicate DHCP
servers and firewall flushes. Android policy rules, validated connectivity and
HTTPS as root and an app UID with the Internet group passed on the matched
kernel. Check WebView interaction separately from routing.

`52_waydroid.nft` adds bridge-scoped DHCP/DNS and IPv4 forwarding to this
rootfs's existing `inet filter` table. Install it under `/etc/nftables.d/` after
checking the existing chain names and subnet. Keep Waydroid's own NAT rules and
the host's established-return rule. Accepting packets in a separate base chain
does not override a later drop in the host firewall. HTTPS from an Android app
UID and the validated Android network passed again after a host reboot.

## Task profiles on a cgroup v2 host

The Android 13 image defines `MaxPerformance` as a CPU-v1 `top-app` group
join. The tested host uses unified cgroup v2 and does not expose `/dev/cpuctl`.
The vendor profile therefore uses the supported foreground timer slack of
50,000 ns, while CPU allocation stays under the host scheduler and Waydroid
service cgroup. This avoids a failing CPU-v1 operation; it does not reproduce
Android CPU-v1 group weights or force a performance governor. Other task
profiles and the host cgroup hierarchy are left unchanged.

A direct `SetTaskProfiles(..., {"MaxPerformance"}, false)` call failed before
this override and succeeded afterwards. This message does not indicate
software video decoding; inspect the selected Codec2 component and Iris device
file descriptors to establish that separately. The override targets the tested
Android 13 image, and must be reviewed for other Android releases.
