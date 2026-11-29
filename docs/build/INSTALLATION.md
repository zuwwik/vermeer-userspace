# Перенос BSP в rootfs

Работайте с **не загруженной** целевой системой. Сначала установите stage3 и пакеты
дистрибутива. Для Gentoo предпочтителен [локальный ebuild](../../packaging/gentoo/README.md),
чтобы Portage учитывал файлы. Ручной установщик не переписывает базу Portage.

```sh
./install.sh --rootfs /mnt/gentoo --bundle output/glibc-systemd --dry-run
```

Сверьте каждый `REPLACE` с `equery belongs /путь` внутри целевой Gentoo. Особенно
важны libcamera, libfprint и iio-sensor-proxy: это замены конкретных версий, а не
совместимые файлы для любого дистрибутива. Исключите штатные конфликтующие пакеты
или оформите замены через overlay. После ревью:

```sh
sudo ./install.sh --rootfs /mnt/gentoo --bundle output/glibc-systemd --replace-existing
```

Установщик проверяет SHA256, ARM64/libc, пути, сохраняет предыдущие файлы,
владельцев и режимы в `/var/backups/vermeer-bsp/<id>/`, пишет через fsync/rename.
Он не запускает службы и не меняет загрузочные разделы. Для отката:

```sh
sudo ./install.sh --rootfs /mnt/gentoo \
  --restore /mnt/gentoo/var/backups/vermeer-bsp/ID --dry-run
sudo ./install.sh --rootfs /mnt/gentoo \
  --restore /mnt/gentoo/var/backups/vermeer-bsp/ID
```

Если файл изменился после установки, откат останавливается: сохраните изменение
и восстановите исходное установленное содержимое либо выполните ручное слияние.
Бэкап файлов не заменяет Btrfs snapshot или резервную копию вне телефона.

Далее установите совпадающие модули ядра, выполните в target `depmod <release>`,
`ldconfig` (glibc), `systemd-sysusers`, `systemd-tmpfiles --create`. Для musl нет
glibc ld.so.cache; используйте штатный путь поиска musl. Не копируйте
`/etc/ld-musl-aarch64.path` с Nura в glibc.

Подключите **личные** firmware/calibration/profile, проверьте права, затем
включайте службы из [списка](../reference/SERVICE_LIST.md). Ручное копирование
только `rootfs/` допустимо в новой пустой системе с `rsync -aHAX --numeric-ids`,
но лишает автоматического конфликта/отката. Не копируйте поверх работающего HAL.
