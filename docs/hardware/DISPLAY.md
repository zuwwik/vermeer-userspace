# Дисплей

## Устройство и зависимости

N11 DSI/DSC, 1440×3200; CONFIG_DRM_MSM_DSI и DPU. Встроенный экран реально работает в текущем Plasma Wayland. Частоты и тайминги берутся из board DTS, не из похожего планшета.

Mesa Freedreno/EGL/GBM, logind/seat, Wayland compositor. DTB ядра и DTB U-Boot имеют разные назначения.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
ls /sys/class/drm
cat /sys/class/drm/card*-DSI-1/modes
journalctl -b -u sddm --no-pager
kscreen-doctor -o
```

Чёрный экран после TTY: сначала compositor/session logs и EGL renderer, не прошивка UFS. Поворот KDE может уже менять координаты Waydroid; двойная коррекция делает 90° ошибку. Панели KDE влияют на доступный fullscreen размер.

## Отключение и возврат

Отключение compositor оставляет консоль; stop sddm завершает графические сессии. Не отключайте панель/DPU в DTS как средство исправить user-конфиг. Возврат рабочего DTB и session profile.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
