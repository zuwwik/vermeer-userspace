# Стабильное ядро

Fork vermeer-mainline, ветка vermeer-7.2-stable, точный commit в sources.lock.
Рабочий Image #16 остался прежним, а модуль Iris был обновлён с тем же vermagic.
Новая сборка по текущим исходникам уже включает изменения в единый согласованный набор.

Одинаковое ARM64 ядро может обслуживать glibc и musl: libc относится к userspace.
Согласовывать нужно kernel UAPI/настройки, firmware, DTB, модули и возможности
initramfs. Общие модули устанавливаются в **каждый** rootfs с точным kernelrelease.
[Сборка](BUILD.md), [настройки](CONFIGURATION.md), [обновление](UPDATING.md).
