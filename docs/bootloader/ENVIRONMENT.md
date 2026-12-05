# ESP и env whitelist

Прежняя Nura использует GPT name `esp` и `/EFI/vermeer/boot.env` version1:
Image.gz, полный Linux DTB и их SHA256. Она загружается без initramfs.

Сборщик Gentoo создаёт version2 для U-Boot `5bcd0f19d955`, закреплённого в
sources.lock и проверенного с установленной Gentoo. Пример структуры
(UUID и хеши ниже — placeholders):

```text
vermeer_config_version=2
linux_args=earlycon clk_ignore_unused pd_ignore_unused plymouth.ignore-serial-consoles console=ttyGS0 console=tty0 root=UUID=ROOT_FS_UUID rootfstype=btrfs rootflags=subvol=@ rootwait rw
linux_kernel_sha256=SHA256_OF_IMAGE_GZ
linux_dtb_sha256=SHA256_OF_LINUX_DTB
linux_initrd_sha256=SHA256_OF_INITRAMFS
```

Не копируйте placeholders: images записывает реальные значения из созданной ФС
и SHA256 payload. Файлы лежат в `/EFI/vermeer/linux/`: `Image.gz`,
`sm8550-xiaomi-vermeer.dtb`, `initramfs.img`. Размер initramfs ограничен128MiB.
Сохраняется **его** filesize до booti, независимо от последующих чтений.

Whitelist включает только version, linux_args и три хеша; произвольный env script
с ESP не импортируется. Version1 остаётся поддержанной без initrd.
Обновление одного boot.env не добавляет initrd старому прошитому loader.
[Меню и версии](BOOT_MENU.md), [сборка](BUILD.md).

Рабочие earlycon/clk_ignore_unused/pd_ignore_unused параметры сохранены для первой
Gentoo. Их изменения проверяйте отдельно от замены rootfs; они не объявляются
окончательным оптимальным энергопрофилем. GPT name `esp` и label FAT32 `LINUX_BOOT`
не являются взаимозаменяемыми именами.
