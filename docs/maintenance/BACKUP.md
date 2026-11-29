# Резервная копия

Перед новой загрузочной схемой сохраните вне телефона kernel/DTB/initrd/modules,
ESP, /etc аппаратной интеграции, список пакетов, source pins, Waydroid overlay/config
и private firmware/calibration отдельно в защищённом архиве. Не публикуйте их в Git.
Бэкап userdata/шаблонов отпечатков — отдельное осознанное решение владельца.

Для **offline** rootfs в каталоге: rsync -aHAX --numeric-ids в отдельный backup tree,
с исключением виртуальных /proc,/sys,/dev,/run и сохранением ACL/xattrs.
Не копируйте меняющиеся базы/контейнер поверх работающих процессов.
Btrfs read-only snapshot и send/receive удобны для стабильного источника;
FAT32 /boot сохраняется отдельно. Проверяйте восстановление и checksum, не только
факт существования tar.gz. Список GPT нужен для всех UFS LUN.

Автоматические file backups installer находятся /var/backups/vermeer-bsp/ID,
Codec2 — /var/backups/vermeer-codec2-ID. Они не заменяют внешнюю полную копию.
