# Bluetooth

## Устройство и зависимости

HCI UART/QCA, CONFIG_BT_HCIUART_QCA, BT_QCA; совместимая BT firmware из своего vendor набора.

bluez и bluetooth.service; PipeWire/WirePlumber BlueZ plugin для звука. Актуальный bluetooth.service запущен, но свежий функциональный pairing/audio тест в этой сессии не выполнялся.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
bluetoothctl list
bluetoothctl show
journalctl -b -u bluetooth --no-pager
```

Если нет контроллера — UART/firmware/rfkill, затем состояние bluetoothd. Pair/connect проверять с реальным устройством; наличие hci0 не доказывает звук. UCM не заменяет Bluetooth codec plugin.

## Отключение и возврат

systemctl stop bluetooth временно выключает управление. disable не отменяет D-Bus activation; runtime mask применяйте осознанно. Возврат unmask/start.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Состояние Nura и ещё не проверенной Gentoo разделено в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
