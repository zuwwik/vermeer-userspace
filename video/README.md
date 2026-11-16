# Iris VA-API video

Install `vermeer-video.conf` as `/etc/modules-load.d/vermeer-video.conf`.
The standard systemd modules loader loads the Qualcomm Iris codec at boot;
this adds no background process. Runtime PM suspends the codec when unused.

The module must be installed under `/lib/modules/$(uname -r)/` with matching
kernel ABI, followed by `depmod -a`. The VA-API userspace package must provide
`/usr/lib/dri/qcom_drv_video.so` and its `msm_drv_video.so` alias. No global
`LIBVA_DRIVER_NAME` override or Firefox sandbox changes are needed.

On Vermeer, qcom-va-driver commit
`0980a1decf26d34c9aa71cd0a4a0d25703a7a17f` was checked with the patched
Iris module for `7.2.0-sm8550-fp2+`. Firefox used hardware VP9 3840×2160;
Iris returned to runtime suspend after playback. A different kernel build
requires rebuilding the module. This integration does not resolve ADSP crashes.

## Install on aarch64 musl

`prebuilt/aarch64-linux-musl/` contains the runtime-only local Alpine package:
the deployed driver library, its MSM alias, license and documentation. Standalone
test programs and CDSP/GPU processing backends are excluded. Verify its hash
against `SHA256SUMS` before installing it:

```sh
sha256sum -c video/SHA256SUMS
apk add --allow-untrusted video/prebuilt/aarch64-linux-musl/qcom-va-driver-1.1.1_git20261115-r1.apk
install -Dm644 video/vermeer-video.conf /etc/modules-load.d/vermeer-video.conf
```

The package is unsigned; `--allow-untrusted` applies to this local package.
Restart video applications after installing. Use `vainfo --display drm --device
/dev/dri/renderD128` to report the available hardware profiles.

## Build

`source.lock` pins the upstream source. Build natively on the aarch64 musl system
with a C/C++ compiler, Meson, Ninja, pkg-config, libva-dev and libdrm-dev:

```sh
git clone https://github.com/radxa-pkg/qcom-va-driver.git
git -C qcom-va-driver checkout 0980a1decf26d34c9aa71cd0a4a0d25703a7a17f
python3 video/build.py --source qcom-va-driver --apk
```

This stages the runtime and creates an APK using `apk mkpkg`; it does not change
the running media stack. Install the matching kernel's Iris module separately.
