# Устройство и рабочая база

Redmi K70 / Poco F6 Pro, codename vermeer, Qualcomm SM8550, ARM64 little-endian.
Рабочая база аудита — Nura (Alpine/musl **с systemd**) на root partition sda31,
Plasma Wayland, ядро7.2.0-sm8550-stable #16. Это не Gentoo и не обычный Alpine OpenRC.
Установленные package versions не всегда определяют реально используемую библиотеку:
у камер и сенсоров есть private runtime paths. См. [статус](../reference/HARDWARE_STATUS.md).

Личный аппарат имеет повреждённый EFS/NV; MPSS отключён только в личном DTB.
Публичные исходники не должны распространять это ограничение на исправные аппараты.
Для общей архитектуры rootfs используйте [Gentoo Desktop](../distributions/GENTOO_DESKTOP.md),
для точных ревизий — [sources.lock](../../sources.lock).
