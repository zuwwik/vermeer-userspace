# Iris: decode/encode

## Устройство и зависимости

CONFIG_VIDEO_QCOM_IRIS=m. Native /dev/video0 decoder, /dev/video1 encoder в текущей загрузке; номера всегда сверять v4l2-ctl/driver, а не угадывать. Firmware qcom/vpu/vpu30_4v.mbn.

./build.sh --components vaapi. Параметры qcom-va-driver: gpu_copy/cdsp_vpp/vulkan_vpp disabled, v4l2_symlink=false. libva backend msm_drv_video.so, host FFmpeg/browser с VAAPI поддержкой.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
LIBVA_DRIVER_NAME=msm vainfo --display drm --device /dev/dri/renderD128
v4l2-ctl --list-devices
journalctl -k -b | grep -Ei "iris|vpu|hfi"
```

В Linux проверены decode+encode одновременно с Android. Android HAL: H264/VP9P0 decode и H264 encode; Linux сохраняет HEVC/Main10/VP9P2/AV1 8/10 согласно vainfo. Для браузера проверьте реальный codec, 2160p, dropped frames, about:support/decoder и CPU: снижение YouTube до1440p не считается 4K успехом.

## Отключение и возврат

Не запускайте rmmod при активных Iris FD. Истинные HFI ошибки не маскируются. Drain fix 9ae5fecb0 и IRQ/power guard f799d3743 закреплены в kernel. После ручной замены модуля проверяйте vermagic/depmod/sync.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
