# Vermeer: документация

Основная цель — чистая Gentoo Desktop ARM64/glibc/systemd/KDE и три компактных
образа. [Начать здесь](distributions/GENTOO_INSTALL_3IMAGES.md), [план сборки](../BUILD-PLAN.md),
[состояние аппаратуры](reference/HARDWARE_STATUS.md). Старые Mobile/два rootfs —
дополнительные варианты, они не меняют актуальную схему Boot/Root/Home.

Функции Gentoo остаются Not tested до реальной загрузки; успешный cross-build
или QEMU не подтверждает работу DSP/камеры/GPU. Личные firmware и калибровки
хранятся отдельно от публичного кода.

## Gentoo

- [Gentoo Desktop: glibc, systemd, KDE Wayland](distributions/GENTOO_DESKTOP.md)
- [Основная установка: чистая Gentoo и три компактных img](distributions/GENTOO_INSTALL_3IMAGES.md)
- [Gentoo Mobile с Phosh](distributions/GENTOO_MOBILE.md)

## Сборка и установка

- [Интерфейсы скриптов](build/BUILD_SCRIPTS.md)
- [Cross-сборка: glibc и musl](build/CROSS_COMPILATION.md)
- [Зависимости сборки](build/DEPENDENCIES.md)
- [Состав, ABI и лицензии пакета](build/HARDWARE_PACKAGE.md)
- [Перенос BSP в rootfs](build/INSTALLATION.md)
- [ARM64 chroot на x86_64](build/QEMU_CHROOT.md)
- [Ускорение Gentoo через matching GCC и distcc](build/COMPILER_OFFLOAD.md)
- [Нативная сборка на телефоне и продолжение](build/NATIVE_GENTOO.md)
- [Быстрая сборка на ПК](build/QUICK_START.md)
- [Целевой SDK / sysroot](build/SYSROOT.md)

## Устройство и загрузочная цепочка

- [Цепочка загрузки](device/BOOT_CHAIN.md)
- [Карта аппаратуры](device/HARDWARE.md)
- [Ограничения и доказательства](device/KNOWN_LIMITATIONS.md)
- [Устройство и рабочая база](device/OVERVIEW.md)
- [Разделы](device/PARTITIONS.md)

## Ядро

- [Ядро и модули](kernel/BUILD.md)
- [Конфигурация ядра](kernel/CONFIGURATION.md)
- [Device Tree](kernel/DEVICE_TREE.md)
- [Firmware: происхождение, слот и приватные входные данные](kernel/FIRMWARE.md)
- [Generic initramfs](kernel/INITRAMFS.md)
- [Совпадающие модули](kernel/MODULES.md)
- [Стабильное ядро](kernel/OVERVIEW.md)
- [Важные исправления](kernel/PATCHES.md)
- [Обновление ядра](kernel/UPDATING.md)

## U-Boot

- [Меню U-Boot и загрузка Gentoo](bootloader/BOOT_MENU.md)
- [Сборка U-Boot](bootloader/BUILD.md)
- [ESP и env whitelist](bootloader/ENVIRONMENT.md)
- [Два Fastboot](bootloader/FASTBOOT.md)
- [UMS: целый LUN и выход](bootloader/MASS_STORAGE.md)
- [Восстановление загрузки](bootloader/RECOVERY.md)
- [UFS в U-Boot и Linux](bootloader/UFS.md)
- [Порт U-Boot](bootloader/U_BOOT.md)

## Аппаратная поддержка

- [Звук и усилители](hardware/AUDIO.md)
- [Аккумулятор](hardware/BATTERY.md)
- [Bluetooth](hardware/BLUETOOTH.md)
- [Кнопки](hardware/BUTTONS.md)
- [Камеры Linux и Waydroid](hardware/CAMERAS.md)
- [Зарядка](hardware/CHARGING.md)
- [Дисплей](hardware/DISPLAY.md)
- [Goodix optical fingerprint: native Linux](hardware/FINGERPRINT.md)
- [Фонарик](hardware/FLASHLIGHT.md)
- [GPU Adreno A740](hardware/GPU.md)
- [Микрофоны](hardware/MICROPHONES.md)
- [Личный no-modem профиль](hardware/MODEM.md)
- [Управление питанием](hardware/POWER_MANAGEMENT.md)
- [Аппаратная поддержка](hardware/README.md)
- [SSC: датчики и ориентация](hardware/SENSORS.md)
- [Сон и пробуждение](hardware/SUSPEND_RESUME.md)
- [Температуры и производительность](hardware/THERMAL.md)
- [Тачскрин](hardware/TOUCHSCREEN.md)
- [UFS Linux](hardware/UFS.md)
- [USB: Linux и U-Boot](hardware/USB.md)
- [Вибрация](hardware/VIBRATION.md)
- [Iris: decode/encode](hardware/VIDEO_CODECS.md)
- [Vulkan](hardware/VULKAN.md)
- [Waydroid: сеть, сенсоры, камеры, Iris](hardware/WAYDROID.md)
- [Wi-Fi](hardware/WIFI.md)

## Системная интеграция

- [Btrfs: компактные образы и дополнительные варианты](system/BTRFS.md)
- [D-Bus и polkit](system/DBUS.md)
- [Сеть Linux и Waydroid](system/NETWORK.md)
- [OpenRC: ручная адаптация, Not tested](system/OPENRC.md)
- [Runit: адаптация, Not tested](system/RUNIT.md)
- [Общие приложения](system/SHARED_APPS.md)
- [Общий Home и отдельные настройки](system/SHARED_HOME.md)
- [Systemd профиль](system/SYSTEMD.md)
- [Устройства и права](system/UDEV.md)
- [Zram](system/ZRAM.md)

## Обслуживание

- [Обновление телефона и rootfs на ПК](maintenance/UPDATING_GENTOO.md)
- [Резервная копия](maintenance/BACKUP.md)
- [Откат](maintenance/RESTORE.md)
- [Диагностика по симптомам](maintenance/TROUBLESHOOTING.md)

## Справочник

- [Параметры и границы](reference/BUILD_OPTIONS.md)
- [Изменения 29.11.2026](reference/CHANGELOG.md)
- [Файлы, назначение и переносимость](reference/FILE_MANIFEST.md)
- [Состояние аппаратуры](reference/HARDWARE_STATUS.md)
- [Службы и порядок запуска](reference/SERVICE_LIST.md)
- [Закреплённые исходники](reference/SOURCE_REPOSITORIES.md)
