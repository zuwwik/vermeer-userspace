# USB: Linux и U-Boot

## Устройство и зависимости

DWC3/QMP/type-C/role-switch/VBUS — взаимосвязанные части. Linux gadget и U-Boot gadget имеют разную реализацию; U-Boot host отключён.

В Linux один владелец configfs UDC: serial/network/Waydroid не должны перепривязывать UDC одновременно. Эталон имеет vermeer-usb-serial.service.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
ls /sys/class/udc
cat /sys/class/usb_role/*/role
lsusb -t
journalctl -k -b | grep -Ei "usb|dwc3|typec|vbus"
```

Клава OTG требует роли host **и VBUS питания**, root hub в lsusb ещё не доказывает питание downstream. После прежних abort host в U-Boot не включается «как на sm7150». Для Linux тестировать реальную клавиатуру и выход из suspend отдельно.

## Отключение и возврат

Перед сменой gadget отключайте только его управляющую службу. Не выгружайте контроллер при активном mass-storage. Непроверенное USB runtime-PM udev правило не включено в BSP.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
