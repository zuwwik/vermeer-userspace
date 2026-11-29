# SSC: датчики и ориентация

## Устройство и зависимости

FastRPC ADSP rootpd/sensorspd → libssc → patched iio-sensor-proxy. Mount matrix -1,0,0;0,-1,0;0,0,1, light type ambient_light_back.

./build.sh --components sensors. hexagonrpc0.5 registry patch и iio-sensor-proxy3.9 recovery/initial-claims patch зафиксированы. Нужны vendor DSP libs, SOC metadata, совместимый private SSC registry profile; одного ARM64 daemon недостаточно.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
systemctl status hexagonrpcd-adsp-rootpd hexagonrpcd-adsp-sensorspd iio-sensor-proxy
monitor-sensor
journalctl -b -u iio-sensor-proxy --no-pager
```

monitor-sensor запускайте от desktop user с polkit; root-проверка может не иметь ожидаемых сессионных разрешений. На Nura проверены native orientation/light и пять реальных Android streams. Availability/recovery patch возвращает подписки после FastRPC endpoint replacement; не исправляет сам по себе исключение DSP firmware.

## Отключение и возврат

Stop iio-sensor-proxy отключает native API, но не Android direct libssc. Stop sensorspd влияет на оба. Не запускайте второй rootpd. Удаление modem programs не должно удалять FastRPC/ADSP/QRTR.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Состояние Nura и ещё не проверенной Gentoo разделено в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
