# Waydroid: сеть, сенсоры, камеры, Iris

## Устройство и зависимости

Android13 ARM64-only image; host libc musl/glibc не меняет его Bionic ABI. Framework, camera/Codec2/HIDL libraries должны соответствовать API33.

./build.sh --components waydroid. Native SSC bridge пересобирается с libgbinder/libglibutil/libssc/wayland-client; Android overlay остаётся ARM64/Bionic. Установочные файлы лежат в /usr/local/share/vermeer-waydroid, применяются отдельно при остановленном контейнере.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
waydroid status
systemctl status waydroid-container vermeer-waydroid-sensors
waydroid shell dumpsys sensorservice
waydroid shell dumpsys media.camera
```

Контейнер автоматически freezes в idle: перед lxc-attach при необходимости timeout 3 waydroid container unfreeze. Сеть проверяйте HTTPS обычным app UID, не только ping root. Firewall bridge DHCP/DNS/FORWARD добавляйте в существующие chains; не flush ruleset. MaxPerformance CPU-v1 top-app заменён timer-slack compatibility profile на host cgroup v2; CPU weights этим не эмулируются.

## Отключение и возврат

Остановить: user waydroid session stop, затем root waydroid container stop. Не менять mapped .so живого HAL. Используйте install-codec2.py --include-camera с проверкой SHA/ELF, fsync/backup. Не удаляйте /home/USER/.local/share/waydroid/data.

Начиная с `waydroid-1.6.3-r2::vermeer-gentoo`, Waydroid останавливает
`vermeer-waydroid-sensors.service` перед выключением Android. Это отменяет
повторный запуск моста после закрытия сессии и обращения к закрытому Binder.
Состояние службы проверяется командой `systemctl is-active vermeer-waydroid-sensors.service`.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
