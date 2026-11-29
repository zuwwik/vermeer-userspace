# Меню U-Boot и загрузка Gentoo

Проверенный на Nura профиль0c91580 содержит Linux, Fastboot, USB console, shell,
Board information, USB storage, Restart, Power off, Reboot to bootloader.
Таймаут 30 секунд. Android и переключателя слотов нет.

Закреплённая в `sources.lock` ветка `vermeer-gentoo-images`, commit03e3efdf,
добавляет initramfs. Пункт Linux назван Gentoo Linux; прежняя конфигурация
version1 поддерживается. Сборка и упаковка v4 прошли; загрузка новой Gentoo на
телефоне ещё **Not tested**. Не смешивайте эти два уровня проверки.

Последовательность: `ufs init 0` → `scsi scan` → поиск GPT name `esp` →
импорт `/EFI/vermeer/boot.env` по whitelist → загрузка Image.gz/DTB, SHA256 →
для version2 загрузка initramfs, сохранение размера, SHA256 → `booti`.
Готовность UFS кэшируется, шина не сканируется на каждое нажатие кнопки.

| Конфигурация ESP | Вызов |
|---|---|
| version1, два хеша | `booti ${kernel_addr_r} - ${fdt_addr_r}` |
| version2, три хеша | `booti ${kernel_addr_r} ${ramdisk_addr_r}:${linux_initrd_size} ${fdt_addr_r}` |

Новый сборщик трёх образов создаёт version2: Image.gz, полный Linux DTB,
initramfs и хеши; root задаётся **UUID созданной Btrfs ФС**, subvol=`@`.
`linux_args` содержит рабочие начальные SM8550 параметры из текущей установки.
Initramfs ограничен 128MiB, адрес берётся из существующего LMB allocator порта.
Фиксированные адреса от другого устройства не добавляются.

GPT name загрузочного раздела остаётся `esp`. FAT32 filesystem label
`LINUX_BOOT` не заменяет GPT name. Не переименовывайте раздел в `linux_boot`
только из-за имени выходного файла `linux_boot.img`.

`boot.env` принимает только version, args и хеши; произвольные команды с ESP
не импортируются. Меню задаётся board env при сборке. Не меняются UFS link,
regulator/USB host политики, active slot или boot-control metadata.

Первый тест новой ветки выполняйте временным `fastboot boot` после подготовки
резервных boot/vendor_boot и рабочего ESP. Этот проект автоматически не прошивает
образ и не создаёт GPT. Старый вариант с двумя Gentoo/Recovery остаётся отдельной
архитектурой и в основное меню не включён.
