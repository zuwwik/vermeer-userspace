# Разделы

Фактическая Nura: ESP sda30 label `esp`, root sda31, F2FS. Android boot chain
имеет несколько UFS LUN и A/B группы. Имена устройств в Linux и U-Boot не совпадают
с Android by-name по смыслу; сверяйте GPT каждого LUN.

```sh
lsblk -o NAME,SIZE,FSTYPE,LABEL,PARTLABEL,UUID,PARTUUID,MOUNTPOINTS
findmnt /
ls -l /dev/disk/by-partlabel
```

Основная будущая схема: sda30 Boot1GiB FAT32, sda31 Root100GiB Btrfs,
sda32 Home280GiB Btrfs. Она **не применена**. GPT name `esp` остаётся для U-Boot.
Сборщик делает mkfs только новых обычных файлов на ПК, создаёт sparse образы с
начальными ФС1/12/0.5GiB; block devices телефона он не форматирует и не прошивает.
См. [Gentoo и три образа](../distributions/GENTOO_INSTALL_3IMAGES.md).

Не публикуйте уникальные идентификаторы/заводские дампы в Git. Старый вариант
Mobile/Desktop/shared_apps/recovery — дополнительный план. См.
[Btrfs](../system/BTRFS.md). GPT write, fastboot flash и erase в сборщике отсутствуют.
