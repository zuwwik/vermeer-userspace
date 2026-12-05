# Vulkan

## Устройство и зависимости

Turnip — Mesa Vulkan-драйвер Adreno; он не является Iris видеодекодером.

media-libs/mesa[vulkan] с freedreno, Vulkan loader/tools. Android использует свой image Mesa; нативные musl/glibc .so нельзя положить в Android vendor.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
vulkaninfo --summary
ls /usr/share/vulkan/icd.d
```

Проверьте фактическое физическое устройство и отсутствие forced lavapipe ICD environment. Успешный vulkaninfo не доказывает плавность браузера/аппаратный video decode.

## Отключение и возврат

Уберите только локальные VK_ICD_FILENAMES/VK_DRIVER_FILES overrides и вернитесь к package defaults. Не удаляйте все ICD файлы из дистрибутива.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).

## FFmpeg Vulkan flip

FFmpeg 8.1.3 вычислял координаты зеркального отражения как `size - pos`,
из-за чего первая строка или колонка читалась за границей изображения.
`patches/ffmpeg-8.1.3-vulkan-flip-coordinates.patch` использует `size - 1 - pos`.
После установки исправления копирование и горизонтальное, вертикальное и
двойное отражение совпали с CPU побитово для 60 кадров в каждом из форматов
NV12, YUV420P и RGBA. Это исправление фильтра; связь со старыми артефактами
YouTube отдельно не доказана.
