# UFS Linux

## Устройство и зависимости

CONFIG_SCSI_UFSHCD=y, SCSI_UFS_QCOM=y, PHY_QCOM_QMP_UFS=y. Это built-in путь доступа к rootfs. Частоты/gear в Linux управляются его драйвером, не меню U-Boot.

Не требует пользовательского daemon для обычного I/O. Модули ФС должны быть builtin/initramfs до root mount.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
lsblk -o NAME,SIZE,FSTYPE,PARTLABEL,PARTUUID,MOUNTPOINTS
findmnt /
journalctl -k -b | grep -Ei "ufs|scsi|I/O error"
```

Проверяйте все LUN и точные labels. Нельзя считать все sdaN постоянными после GPT изменений. При ошибках сначала бэкап; не выполнять blind fsck --repair/format/reprovision. UMS и RO config protection описаны отдельно.

## Отключение и возврат

Не отключайте UFS/QMP в DTS работающего rootfs. На rootfs без альтернативного носителя это делает загрузку невозможной. Возврат прежнего kernel/DTB через штатный recovery.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
