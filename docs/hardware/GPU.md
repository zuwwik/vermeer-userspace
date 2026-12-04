# GPU Adreno A740

## Устройство и зависимости

CONFIG_DRM_MSM=y, GMU/ZAP firmware, Mesa Freedreno OpenGL и Turnip Vulkan. Linux и Android используют общий DRM kernel driver и отдельные userspace ABI.

Дистрибутивная Mesa с VIDEO_CARDS=freedreno, libdrm, EGL/GBM. Builder не копирует Nura Mesa в glibc и не форсирует GPU clocks.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
ls -l /dev/dri
eglinfo -B
vulkaninfo --summary
journalctl -k -b | grep -Ei "msm|gmu|gpu|iommu"
```

Renderer должен быть Adreno/Freedreno, не llvmpipe/lavapipe. При freeze сохраняйте pstore/journal, частоты/термоданные и сценарий. Не читайте debugfs dri/0/gpu как безобидный счётчик: в этом стеке он связан со snapshot/fault diagnostics.

## Отключение и возврат

Не выгружайте DRM под работающим compositor. Не выключайте thermal/rpmh для скорости. Откат Mesa делайте согласованным пакетом с библиотеками, не одним .so.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
