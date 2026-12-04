# Тачскрин

## Устройство и зависимости

Goodix Berlin SPI, CONFIG_TOUCHSCREEN_GOODIX_BERLIN_SPI=y; board compatible goodix,gt9916S/gt9916. Не путать с оптическим Goodix fingerprint.

Драйвер built-in, libinput, compositor. Отдельный Android touch HAL для Linux не нужен.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
libinput list-devices
cat /proc/bus/input/devices
journalctl -k -b | grep -i goodix
```

Сравните события libinput debug-events при касании с анимацией compositor. Рывки touch при гладкой мыши могут быть input/gesture/frame pacing, а не GPU frequency. Записывайте конкретный сценарий и frametimes, не меняйте все governors одновременно.

## Отключение и возврат

Built-in драйвер нельзя rmmod. Для постоянного отключения нужен отдельный kernel/DTB; обычно достаточно конфигурации compositor. Возврат рабочей конфигурации input.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
