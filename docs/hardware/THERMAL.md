# Температуры и производительность

## Устройство и зависимости

QCOM TSENS/LMH/cpufreq/devfreq. Частоты снижаются при термолимите; это надо измерять до приписывания рывков GPU/видеодекодеру.

Штатные thermal governors ядра; не устанавливать постоянный performance override и не отключать thermal zones.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
grep . /sys/class/thermal/thermal_zone*/type
grep . /sys/class/thermal/thermal_zone*/temp
grep . /sys/devices/system/cpu/cpufreq/policy*/scaling_cur_freq
```

Сравните начало 4K и минуту спустя: codec, resolution, dropped frames, температуру и частоты. Видео после автоматического снижения разрешения не доказывает исправление. Не меняйте CPU/GPU/refresh rate одновременно.

## Отключение и возврат

Откатите только собственный tuning drop-in, вернитесь к defaults. Не используйте DTS thermal disable как «стабильный» профиль.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
