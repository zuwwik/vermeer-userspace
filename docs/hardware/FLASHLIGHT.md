# Фонарик

## Устройство и зависимости

LED class white:flash-0, отдельное устройство от preview камеры.

Udev 71-vermeer-torch.rules; generic toggle-flash и KDE vermeer-controls из userspace. Право записи только активному разрешённому пользователю.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
cat /sys/class/leds/white:flash-0/max_brightness
cat /sys/class/leds/white:flash-0/brightness
```

Физический тест включает свет и затем обязан выключить его. Не оставляйте torch включённым при длинном тесте/перегреве. KScreen-based vermeer-controls — KDE-специфичный frontend; Phosh его не обязан поддерживать.

## Отключение и возврат

Отключите launcher/rule, не всю PMIC LED подсистему. Возврат компонента controls и udev reload.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
