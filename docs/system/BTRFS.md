# Btrfs: компактные образы и дополнительные варианты

Основная схема сейчас — **одна Gentoo**, отдельные Boot/Root/Home:
[инструкция](../distributions/GENTOO_INSTALL_3IMAGES.md). Root image12GiB
с default subvolume `@`, Home512MiB без subvol; обе ФС расширяются при первом
запуске после проверки UUID. Размеры будущих разделов100/280GiB не передаются
в mkfs образов. Ниже — дополнительный вариант с двумя независимыми rootfs.

Целевая будущая схема: `linux_boot` FAT32, `gentoo_mobile` и `gentoo_desktop` Btrfs,
`shared_apps` Btrfs, `home` Btrfs, `recovery` ext4. Сейчас Nura на `/dev/sda31`,
ESP `/dev/sda30` с label `esp`. Новая GPT **не создавалась**. Не выполняйте mkfs
по этим старым номерам. Сначала нужен отдельный подтверждённый план переноса данных.

На уже созданной и смонтированной Btrfs **целевой** ФС удобно иметь `@`, `@log`,
`@cache`, `@snapshots`. Создание subvolume не форматирует ФС, но меняет её:

```sh
btrfs subvolume create /mnt/new-desktop/@
btrfs subvolume create /mnt/new-desktop/@log
btrfs subvolume create /mnt/new-desktop/@cache
btrfs subvolume create /mnt/new-desktop/@snapshots
```

Выполняйте только на заранее проверенной новой ФС. Отдельные подтома не попадают
автоматически в snapshot родительского root. Для root разумны `noatime,compress=zstd:3`,
CoW по умолчанию. Не отключайте CoW глобально ради скорости; это меняет свойства
checksums/compression. Официальное [руководство Btrfs](https://btrfs.readthedocs.io/).

Пример Desktop `/etc/fstab` (UUID обязательно заменить):

```fstab
UUID=DESKTOP-UUID / btrfs noatime,compress=zstd:3,subvol=@ 0 0
UUID=DESKTOP-UUID /var/log btrfs noatime,compress=zstd:3,subvol=@log 0 0
UUID=DESKTOP-UUID /var/cache btrfs noatime,compress=zstd:3,subvol=@cache 0 0
UUID=DESKTOP-UUID /.snapshots btrfs noatime,compress=zstd:3,subvol=@snapshots 0 0
UUID=HOME-UUID /home btrfs noatime,compress=zstd:3 0 0
UUID=APPS-UUID /shared/apps btrfs noatime,compress=zstd:3 0 0
UUID=BOOT-UUID /boot vfat umask=0077,noatime 0 2
```

Mobile использует **свой** `MOBILE-UUID` в первых четырёх строках; Home/Apps/Boot
общие. Параметры subvolume в fstab и cmdline должны совпадать. Проверки:
`findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS`, `btrfs subvolume list /`, `btrfs filesystem usage /`.

Перед обновлением: `btrfs subvolume snapshot -r / /.snapshots/pre-update-ID`.
Snapshot root не включает отдельные `/home`, `/var/log` и FAT32 `/boot`.
Сохраните соответствующий kernel/DTB/initrd и модули отдельно. Не откатывайте
только библиотеки без согласования Portage DB в том же snapshot.

Scrub: `btrfs scrub start -B /`; просмотр `btrfs scrub status /`.
На одной копии scrub обнаруживает ошибку, но не создаёт данные для её исправления.
TRIM — штатный `fstrim.timer`, сначала `fstrim --dry-run -v /`, без частого принудительного
trim в фоне. Snapshot не является бэкапом от потери UFS.
