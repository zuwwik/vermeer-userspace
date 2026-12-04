# Аккумулятор

## Устройство и зависимости

QCOM battery manager/PMIC GLINK и fuel-gauge по DTS. MPSS off не должен отключать PMIC GLINK или ADSP.

UPower/PowerDevil используют power_supply. Реальные значения и единицы зависят от конкретного power_supply; не задавайте выдуманный коэффициент.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
upower -d
grep . /sys/class/power_supply/*/uevent
```

Проверяйте STATUS/CAPACITY/VOLTAGE_NOW/CURRENT_NOW и знак тока. Отсутствующий узел после DSP crash не означает физическую поломку батареи. Измерение расхода проводить на одинаковой яркости, радио, нагрузке и длительности.

## Отключение и возврат

Не выключайте thermal/зарядный драйвер ради экономии. Остановить UPower можно для диагностики UI, но это не выключает аппаратную зарядку.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
