# Изменения

## 05.12.2026: обновление U-Boot

- Закреплён `5bcd0f19d955`: профиль Gentoo/initramfs объединён с upstream
  `3257d2b37b` (34 новых коммита без merge). Конфигурация Vermeer и бинарный
  control DTB совпадают с предыдущей закреплённой сборкой; драйверы и политики
  UFS, Qualcomm clocks/PHY, меню и слоты не менялись.
- На телефоне проверены SHA-256 прошитых boot/vendor_boot, повторные чтения
  шести UFS LUN, пять загрузок kernel/DTB/initramfs, Fastboot RAM download,
  чтение через USB Mass Storage, запуск Gentoo и повторная загрузка после
  штатной перезагрузки Linux. Камеры, VAAPI encode/decode
  и микрофон прошли проверку после загрузки. Длительная автономная работа и
  USB host в U-Boot этими проверками не подтверждаются.

## 30.11.2026: чистая Gentoo, три компактных образа

- Основной план заменён одной Gentoo glibc/systemd/KDE, Boot/Root/Home.
  Начальные ФС1/12/0.5GiB, Android sparse и UUID-проверенное расширение Root/Home
  при первой загрузке. Размеры разделов100/280GiB не задают размер файлов.
- Проверены подписанный ARM64 stage3, Portage snapshot, изолированный ARM chroot,
  несколько UID, private PTY и настоящая компиляция пакетов. Используется новый
  pinned static QEMU, CHOST stage3 сохраняется, CPU flags не включают SVE.
- Добавлены этапы/checkpoints/logs, shell для редактирования дерева, kernel/SDK/BSP,
  private firmware import и отдельные Gentoo component packages.
- U-Boot03e3efdf собран из чистого pinned source; version2 поддерживает SHA-256
  и ограниченную передачу initramfs. UFS/USB/slot политика не менялась.
- Тестовые файловые образы прошли Btrfs/FAT check, UUID и Android sparse round trip;
  installer/rollback/path guards и BSP partial resume прошли проверки.
- Media topology пересобрана из исходников, SHA256 совпал с рабочим бинарником.
- Общие настройки оставляют модем включённым; личный ignored config отключает
  только MPSS/cellular IPA в выходном DTB и маскирует службу ModemManager.
- Полный Gentoo образ и реальная загрузка на телефоне ещё не подтверждены:
  смотрите текущие checkpoints и hardware Not tested, а не только этот список.

## 29.11.2026: стабильность и перенос аппаратной поддержки

- Iris drain acknowledgement и IRQ/power lifecycle исправлены в stable source;
  пять циклов Android4K decode+surface encode одновременно с native VAAPI transcode
  прошли после backport. Полная причина старого hang не доказана.
- Codec2 overlay получает проверку ELF/SHA, durable replace и backup; повреждённая
  после hard reset library была восстановлена. Android HAL снова запускается.
- Rear camera mirror false сохранён; все три Camera2 streams возвращали кадры.
- Sensors recovery/availability source и совпадающий native runtime опубликованы.
- Источники используемых camera provider и native Waydroid SSC bridge опубликованы.
- SSH PAM sleep inhibitor удалён; systemctl/KDE deep suspend success2/fail0.
- MaxPerformance несовместим с Android CPU-v1 группой на host cgroupv2; vendor
  fallback оставляет CPU allocation хосту, корректный вызов теперь проходит.
- Создан portable build kit с отдельными SDK/libc, manifest/rollback/Portage packages
  и документацией. Gentoo runtime остаётся Not tested.
