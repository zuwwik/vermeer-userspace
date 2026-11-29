# Файлы, назначение и переносимость

Полный машинный список выдаёт output/.../manifest.json, включая mode/SHA256/symlink,
а components.json связывает каждый файл с компонентом. Source pins в sources.lock;
точные ABI dependencies из ELF — dependencies.json. Ниже основные группы.

| Назначение | Destination | Источник / ABI / права |
|---|---|---|
| Haptics | /usr/local/bin/vermeer-haptics; share/vermeer-haptics | userspace/haptics, ARM64 selected libc,0755; data0644 |
| Media UCM/topology | /usr/share/alsa/ucm2; /lib/firmware/qcom/sm8550/SM8550-VERMEER-tplg.bin | audio pin, data0644 |
| Amp firmware | /lib/firmware/qcom/sm8550/aw882xx_acf.bin | private verified input, vendor terms |
| Native libraries | /usr/LIBDIR libcamera/libfprint/libssc/libhexagonrpc, helpers | source rebuild, selected libc, package owned |
| Camera SPA plugin | /usr/local/lib/spa-0.2/libcamera/libspa-libcamera.so | matching libcamera/PipeWire ABI,0755 |
| V4L2 bridge | /usr/local/bin/vermeer-camera-compat, /etc/vermeer-camera/compat.json | Python/data,0755/0644 |
| Native FP backend | /usr/LIBDIR/libvermeer-fingerprint.so.0 | selected libc, kernel UAPI |
| FP storage/UI | /usr/local/libexec/vermeer-qtee-storage, /usr/local/bin/vermeer-fingerprint-ui | selected libc; root storage/user UI |
| Goodix TA/calibration | /usr/lib/firmware/goodix/gfvermeer.elf; /usr/local/share/vermeer-fingerprint/calibration | private, immutable; calibration0444 |
| Linux FP state | /var/lib/vermeer-fingerprint | root:root0700, not in package |
| Native sensor profile | /usr/share/qcom/sm8550/Xiaomi/vermeer | own vendor DSP libs/registry + Linux writable state |
| Waydroid native bridge | /usr/local/libexec/vermeer-waydroid-sensord | selected libc; root HIDL service |
| Android HAL payload | /usr/local/share/vermeer-waydroid/waydroid/{codec2,camera}/overlay | AArch64/Bionic/API33, apply stopped container |
| Init integration | /etc/systemd/{system,user}, /etc/udev/rules.d | data, paths/version/init must match |
| Kernel modules | /lib/modules/RELEASE | kernelrelease/vermagic, no libc |

Новые public files устанавливаются root:root,0755 binaries/0644 configs; backup
сохраняет владельца/режим изменяемого файла. Runtime state получает пользователя
службы после sysusers/tmpfiles. Не переносите целиком ld-musl path/PAM/D-Bus/
Portage database. Подмена package-owned file требует явного review/backup либо
нативного ebuild. В Git не входят machine-id/accounts/keys/templates/calibration.
