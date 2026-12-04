# Wi-Fi

## Устройство и зависимости

CONFIG_ATH12K=m; PCIe/WCN7850, board/calibration и firmware должны соответствовать Vermeer. В эталоне текущая SSH-сессия работает через Wi-Fi; это подтверждает передачу данных, но не все режимы точки доступа/диапазоны.

Дистрибутивные NetworkManager, wpa_supplicant либо iwd (один backend), linux-firmware/vendor firmware. Не ставьте второй DHCP-клиент на тот же интерфейс.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
nmcli device status
nmcli -f IN-USE,SSID,SIGNAL device wifi list
ip route
journalctl -b -u NetworkManager --no-pager
```

Если интерфейса нет: журнал ath12k/PCIe/firmware, rfkill list, совпадение модулей ядра. Если есть адрес, но нет сети: DNS и маршруты, затем HTTPS обычным пользователем. Пароль точки доступа задавайте интерактивно, не сохраняйте в публичном shell script.

## Отключение и возврат

Отключение NetworkManager разорвёт Wi-Fi/SSH. Для остановки радио используйте nmcli radio wifi off; возврат on. Не выгружайте драйвер во время удалённого ремонта без другого канала.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
