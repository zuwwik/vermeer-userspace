# Обновление ядра

Сохраните предыдущие Image.gz, DTB, initrd, modules и их manifest на ПК и отдельный
рабочий пункт загрузки. Соберите новый уникальный kernelrelease; сначала проверьте
конфиг и resolved DTB. Установите модули в оба rootfs, затем сформируйте generic
initramfs именно для этого release. Обновляйте ESP комплектом, с хешами.

Не перезаписывайте единственный рабочий kernel, пока новый набор не загружался.
Для rollback rootfs snapshot должен соответствовать /lib/modules и версии
библиотек, а FAT32 /boot сохраняется отдельно. После загрузки выполните verify.sh
и сценарии sleep/audio/camera/Waydroid, затем проверьте journal/pstore.
Не делайте force-push stable ради синхронизации с upstream.
