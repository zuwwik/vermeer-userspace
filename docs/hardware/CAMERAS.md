# Камеры Linux и Waydroid

## Устройство и зависимости

CAMSS + OV16A1Q (front), OVX8000 (main), IMX355 (wide), lens GT9764/DW9768 по board DTS. Private libcamera0.7.2 с system DMA heap preference; software ISP CPU.

./build.sh --components camera. Пересобираются libcamera и совместимый SPA plugin PipeWire1.6.11; не заменяется сервер PipeWire. Nura package libcamera0.8.0 не является реально выбранным private ABI0.7.2. Для V4L2 нужен совпадающий с ядром v4l2loopback.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
cam -l
pw-dump
systemctl --user status vermeer-camera-compat
cat /etc/vermeer-camera/compat.json
```

Все три физические камеры возвращали меняющиеся кадры. Compatibility endpoints /dev/video42/43/44 → Android142/143/144, 768×1024 YUYV. Задние mirror=false; фронт тоже не зеркалится мостом, UI приложения может зеркалить preview. CAMSS сериализуется, native active capture не прерывается. Наличие трёх nodes само по себе не является capture-тестом.

## Отключение и возврат

systemctl --user disable --now vermeer-camera-compat отключает только compatibility streams; native libcamera остаётся. Для возврата enable/start. Не загружайте два SPA libcamera plugin с разным ABI; сверяйте ldd/manifest.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
