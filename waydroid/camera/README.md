# Android 13 camera provider

This is the source patch and matched ARM64 system provider currently used on
Vermeer. `source.lock` pins LineageOS hardware/interfaces; the AOSP source is
Apache-2.0 (NOTICE). The private camera metadata header retains its original
AOSP license. `external_camera_config.xml` retains its BlissOS source attribution.
The provider is not a native Linux libcamera replacement.

The host `vermeer-camera` bridge supplies `/dev/video42`, 43 and 44. Camera2 IDs
142, 143 and 144 select front, main rear and ultrawide. Portrait YUYV, 768x1024,
and the two-buffer XML queue match this bridge. The rear mirror correction lives
in the host bridge JSON. Physical CAMSS use is serialized with native clients.

Stop the Waydroid session and container, verify SHA256SUMS, then use the durable
installer from the repository root:

```sh
python3 waydroid/install-codec2.py --include-camera --dry-run
python3 waydroid/install-codec2.py --include-camera
```

The installer also installs the matching Codec2 overlay; preserve its required
kernel and native MSM gralloc configuration. No Android data directory is copied
or deleted. Restart the container and user session after installation.

To rebuild, check out the pinned hardware/interfaces revision and apply
`vermeer-camera-hal.patch` at its root. Use matching Android 13 VNDK 33 platform
headers/libraries, NDK r25c, and generated camera/graphics/HIDL headers:

```sh
python3 waydroid/camera/build.py --source hardware/interfaces --output build-camera \
  --vndk-include vndk33/include --ndk android-ndk-r25c \
  --android-libs android13-arm64-libs --hidl-headers hidl-headers --jobs 4
```

The link inputs are the exact image libraries; platform libc++ uses `std::__1`,
not the NDK runtime's `std::__ndk1`. A matching full Android tree can instead
build `android.hardware.camera.provider@2.7-external-service` with Soong.
Copy the resulting binary to the overlay's `system/bin/vermeer-camera-provider`
and update hashes. The existing rc provides the intended identity and lifecycle.

`aperture/` contains the source of the small resource overlay enabling auxiliary
camera choices in Aperture. Other applications choose their own camera UI.
Rebuild it with Android SDK aapt2, then zipalign/apksigner using a separately
stored local signing key; no private signing key is distributed. Preserve the
existing overlay certificate on upgrades, or remove the old overlay first.
The provider and normal Camera2 operation do not require this Aperture overlay.

All three cameras returned changing frames in the current integration. This
does not establish Android recording profiles or stock ISP features.
