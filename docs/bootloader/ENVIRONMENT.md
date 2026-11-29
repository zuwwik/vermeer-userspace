# ESP и env whitelist

Текущий ESP: label esp, /EFI/vermeer/boot.env. Формат:

```text
vermeer_config_version=1
linux_args=console=ttyGS0 console=tty0 root=/dev/sda31 rootwait rw
linux_kernel_sha256=SHA256_OF_IMAGE_GZ
linux_dtb_sha256=SHA256_OF_LINUX_DTB
```

Указанные хеши — placeholders; замените выводом sha256sum. Путь к payload:
/EFI/vermeer/linux/Image.gz и sm8550-xiaomi-vermeer.dtb.
Эталонная cmdline может дополнительно содержать earlycon/clk_ignore_unused/
pd_ignore_unused; сохраняйте проверенную строку до отдельного PM теста изменений.
Эти workaround параметры не надо считать оптимальным энергопрофилем навсегда.

Version1 импортирует только перечисленные поля, не произвольный env script.
Initrd отсутствует. Для нового меню требуется явная новая версия loader/config,
как описано в BOOT_MENU, а не скрытая подмена существующего файла.
