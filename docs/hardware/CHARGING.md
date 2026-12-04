# Зарядка

## Устройство и зависимости

Контроллеры BQ/PMIC, power_supply, USB type-C negotiation по board DTS. Стоковая максимальная мощность не подтверждена в mainline.

Те же kernel/firmware/PMIC GLINK, UPower для индикации. Нельзя переносить Android charger HAL .so в native rootfs.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
grep . /sys/class/power_supply/*/uevent
journalctl -k -b | grep -Ei "charg|battery|glink|typec"
```

Проверяйте заряд от реального адаптера, затем suspend/USB unplug. Показатель Charging в UI недостаточен для измерения мощности. При перегреве сохраняйте telemetry и прекращайте нагрузку; не повышайте токовые лимиты наугад.

## Отключение и возврат

Не убирайте charger/thermal nodes из личного no-modem DTB. Возврат — рабочий DTB/firmware, без изменения заводской калибровки.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
