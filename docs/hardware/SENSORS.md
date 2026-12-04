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
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).

## Gentoo: запуск и освещённость

На 03.12.2026 автоповорот проверен в Plasma. При загрузке FastRPC device появляется
раньше готовности SSC. Штатный proxy в этот момент может завершиться с кодом 0;
device-specific drop-in повторяет запуск, включая такое завершение. Подписки
KWin восстанавливаются через стандартный SensorProxy D-Bus API.

Автояркость использует **задний** `ambient_light_back` (tsl2522), не камеру.
Передний TCS3720 виден как `ambient_light`, но его обычный канал в проведённых
тестах выдавал 0 lux. Android также использует vendor raw-интерфейс с отдельной
обработкой/компенсацией. Запрос неподдерживаемого continuous режима raw-канала
вызвал DSP exception в изолированном тесте; такой код в BSP не устанавливается.
Нельзя считать переключение имени датчика реализацией Android-алгоритма.
Передний ALS остаётся отдельным ограничением до корректного разбора протокола.

KWin вызывает `ClaimLight` только при включённой автояркости и `ReleaseLight`
при выключении. Когда клиентов нет, proxy отправляет SSC команду отключения
измерений; FastRPC/ADSP целиком останавливать нельзя, они нужны звуку и другим
датчикам. Для KDE 6.7 сборщик задаёт начальную монотонную кривую яркости вместо
нулевой. Уже обученная пользователем кривая сохраняется.
