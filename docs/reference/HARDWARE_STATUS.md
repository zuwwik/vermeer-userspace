# Состояние аппаратуры на 11.12.2026

Актуальный Gentoo ARM64/glibc, Plasma Wayland, ядро
`7.2.0-vermeer-stable` (`4844081af`). Works относится к указанной проверке,
а не к безусловной гарантии стабильности. Отчёты пользователя и свежие проверки
указаны явно. Тест нового установочного образа учитывается отдельно.

| Component | Status | Evidence / limitation |
|---|---|---|
| Display | Works | Plasma Wayland, native panel mode, brightness controls |
| Touchscreen | Works | Interactive desktop use; long automated stress test not performed |
| Buttons | Works | Power/display-off and volume; U-Boot menu navigation |
| Wi-Fi | Works | AP discovery, association and IP traffic after enabling WPA TKIP support |
| Bluetooth | Works | Pair/connect and headset profiles |
| Bluetooth headset microphone | Works | HFP/mSBC during capture, real nonzero input, return to A2DP/AAC when idle; EasyEffects path also tested |
| Speakers | Works | User confirmed audible media playback; UCM and topology installed |
| Internal microphone | Works | User confirmed capture; current route duplicates one microphone into stereo |
| KDE authorization agent | Works | Polkit KDE Agent 6.7.6 is installed and registered for the graphical session |
| Vibration | Works | Force-feedback motor and Plasma Keyboard key feedback confirmed by user |
| Fingerprint | Works | Enrollment, positive/negative verification and lockscreen unlock. Idle request survived 130 seconds with HBM off; actual unlock after deep sleep verified. KDE/PAM and fprintd suspend/release fixes are required |
| Cameras | Works | Three cameras captured real frames natively and through the Android camera API, including after suspend. MM0 keepalive fix prevents the reproduced CAMSS/RPMh stall. Patched Plasma Camera installed; software ISP quality remains below stock Android |
| GPU / Vulkan | Works | Adreno 740, Mesa Turnip 26.2.7, Vulkan 1.4 device; GPU firmware is available in initramfs and loaded at boot |
| Iris VAAPI decode | Works | Actual 4K H.264 hardware decoding; other advertised codec profiles need separate stream tests |
| Iris VAAPI encode | Works | H.264 hardware encode and decode of the resulting stream |
| Accelerometer / rotation | Works | Sensor events and user-confirmed auto-rotation; automatic SSC/proxy startup verified after reboot |
| Ambient light / automatic brightness | Partial | Rear ALS reports lux and is the chosen sensor. Actual ClaimLight/ReleaseLight and DSP measurement-disable verified; KDE brightness curve fix undergoing validation. Front TCS3720 is not enabled |
| Compass / proximity / gyroscope | Works | Fresh Android SensorManager events from all five physical sensors, finite values and increasing timestamps; native SSC remains available |
| UFS / Btrfs | Works | Full read-only root/home scrubs and 512 MiB fsync/SHA write-read checks passed; device counters zero |
| Zstd root image | Works | Complete mkfs 7.3 release image booted on the phone with compress=zstd:3. Root and home scrubs passed; Btrfs device error counters remain zero |
| ESP / FAT32 | Works | 4096-byte logical sectors; mounted /boot and subsequent Linux boot |
| USB device / serial | Works | Live USB console access |
| USB host in Linux | Works | User reports working OTG; not repeated in the current post-boot checks |
| USB host in U-Boot | Not working | Disabled after earlier controller aborts; USB flash boot not claimed |
| U-Boot menu / Linux boot | Works | 2027.01-rc4 (64346e43f5ae) passed temporary Fastboot boot, USB console, repeated UFS reads and normal Gentoo boot after flashing slot B. Readback SHA-256 matched the embedded-DTB boot image and vendor boot. USB host and Android chainloading remain unsupported |
| Battery monitoring | Works | Capacity, voltage, current and temperature readable; accuracy not calibrated |
| Charging | Works | USB charging detected; maximum charging power and long-duration behavior not validated |
| CPU / GPU power profiles | Works | Saver uses schedutil with big-cluster ceilings 1.786/1.843 GHz; little cluster unchanged. Balanced restores full CPU ranges and dynamic GPU. Performance selects CPU/GPU performance governors at stock limits. Readback and resume tested; battery-life gain not measured |
| VPN | Works | WireGuard encrypted IPv4 and IPv6 traffic passed between isolated network namespaces; TUN and XFRM interfaces created. OpenVPN and its NetworkManager plugin installed; external provider configuration not tested |
| Thermal management | Partial | Stock thermal throttling observed during mixed load; protection unchanged. Some test attempts were stopped by conservative temperature guards; no overnight thermal/battery validation |
| Suspend / resume | Works | Five measured 24–25 second deep-sleep cycles without USB passed; cameras, Iris, microphone and sensors available afterward. Fingerprint unlock after wake previously tested. USB-connected tests woke early; overnight drain is unmeasured |
| Reboot / shutdown | Partial | Linux reboot observed; prolonged shutdown and no-USB behavior need repeated testing |
| Cellular modem / GNSS | Disabled | This individual device has damaged EFS/NV. Public kernel defaults keep modem enabled; private DTB disables it |
| Waydroid on this Gentoo image | Works | Android 13 ARM64-only boots; app-UID HTTPS, three camera streams and five physical sensors tested. Iris H.264 4K decode and H.264 encode passed concurrently with Linux VA-API. Other Android codec profiles retain software implementations; Android cgroup-v1 policy is not fully reproduced on this cgroup-v2 host |
| NFC / infrared | Not tested | No fresh functional test |

The current stable kernel and newly generated generic initramfs rebooted
successfully; VA-API, live camera frames and sensor availability were checked
after that boot.

On 05.12.2026, full 256 MiB and 1 GiB memory-pattern tests passed. Each
power profile completed 120 seconds of concurrent CPU/VM, Vulkan, Iris 4K60
transcode and microphone work. Thirty native camera open/close cycles and five
simultaneous Android/Linux codec cycles passed. No panic, DSP crash or Btrfs
error was observed in those bounded tests.

The December 10 Gentoo maintenance updated 12 Portage packages and the Telegram
and GNOME Flatpaks. Waydroid 1.6.3-r2 stops the Vermeer sensor service at session
shutdown. Two start/stop cycles exercised the cameras, sensors and hardware
codecs. The sensor service stayed stopped afterward. During the December 11
U-Boot validation, both DSPs, Wi-Fi and the sensor proxy came up after boot.

Known boot warnings remain for a PMIC probe and audio device-link ordering.
Known log limitations: a single GMU fenced-register delay was observed without
a GPU reset or hang during the media checks. Android still reports cgroup-v1
policy limitations on the cgroup-v2 host. The new Waydroid/Obsidian release
passed offline filesystem/data checks, sparse-image checks and comparison of
extracted files with the build tree. Full-image boot validation is pending;
the current kernel and generic initramfs have booted successfully. Short tests
do not establish overnight stability.

[Отдельный репозиторий статуса](https://github.com/zuwwik/vermeer-linux-status).
