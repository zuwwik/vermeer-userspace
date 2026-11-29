# Откат

Для файлов BSP остановите клиентов, загрузитесь в другой rootfs/recovery и
используйте install.sh --restore BACKUP --dry-run, затем восстановление.
Установщик проверяет, что файлы не менялись после установки и backup не повреждён.
Для Portage пакетов используйте пакетный rollback с совпадающими ABI, не file restore
поверх базы Portage.

Для Btrfs root rollback выбирайте согласованный root snapshot, сохраняющий Portage DB.
Модули и /boot должны соответствовать выбранному kernel set; Home/Apps откатываются
только отдельно. Нельзя ожидать, что snapshot root вернёт firmware на отдельных
разделах или FAT32 ESP. При boot failure используйте проверенный old kernel/stock
Fastboot сценарий из bootloader/RECOVERY, а не очистку EFS.
