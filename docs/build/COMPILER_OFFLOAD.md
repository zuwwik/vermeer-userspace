# Ускорение сборки Gentoo на x86_64

Обычный `build-gentoo.sh` запускает ARM64 Portage, GCC и linker под QEMU.
Это совместимый, но медленный путь: эмулируются также проверки configure и
тысячи запускаемых процессов. Для этой glibc Gentoo можно вынести компиляцию
C/C++ на процессор ПК через distcc. Portage, preprocessing, linking и программы
для проверки результата продолжают работать в целевой ARM64 среде.

## Подготовка

Сначала выполните fetch/extract/configure из
[основной инструкции](../distributions/GENTOO_INSTALL_3IMAGES.md).
Помимо её инструментов, на ПК нужны native GCC/G++, GNU make, patch, autoconf,
automake, libtool, заголовки GMP/MPFR/MPC/zlib/zstd. Подготовка backend сама
собирается на x86_64 и тоже занимает время.

```sh
python3 scripts/prepare-gentoo-offload.py --jobs 4
python3 scripts/prepare-gentoo-offload.py --verify
python3 scripts/run-gentoo-offload.py all
```

Оба скрипта принимают `--config path/to/config.local.json`.
Не запускайте два сборщика для одного work_dir. Подготовка backend откажется
перезаписывать инструменты, пока локальный compiler server занимает порт3633.

Подготовка закреплена на target GCC16.2.1_p20260926 Gentoo p1, binutils2.47 p1
и glibc2.43. Другой toolchain требует обновления pins и повторной проверки;
обычный ARM cross GCC с ПК автоматически не подставляется. Архивы и Gentoo
patches проверяются по `host-tools.lock`. Вариант musl этим helper не заявлен.

Перед созданием manifest скрипт сравнивает встроенные макросы компиляторов,
байты ARM64 объектов C/C++, затем линкует оба варианта целевым GCC и запускает
их в Gentoo под QEMU. Перед каждым chroot проверяются fingerprints target
compiler configuration, backend, assembler, distcc и compiler aliases.
При обновлении target GCC проверка прервёт сборку до использования старого
backend. Backend не содержит полный target sysroot и предназначен для
компиляции предварительно обработанного C/C++, а не самостоятельной линковки.

## Изоляция и итоговый rootfs

Server работает от пользователя ПК, слушает только `127.0.0.1:3633` и принимает
только перечисленные ARM compiler aliases. Ни TCP insecure mode, ни отключение
Portage sandbox не используются. Gentoo SOCKS patch позволяет клиенту обращаться
к server через штатный proxy network-sandbox. `FEATURES=distcc` задаётся только
окружению сборки; правила RESTRICT пакетов сохраняются.
Runner допускает две независимые сборки пакетов одновременно, с ограничением
load average по числу CPU ПК. Число заданий самого make берётся из make_jobs;
server ограничивает одновременную компиляцию тем же значением.

ARM64 клиент временно примонтирован в `/usr/lib/distcc/bin`. Его locks/state
находятся в `/var/tmp/portage/.distcc`, штатной области Portage, доступной sandbox
также при проверках компилятора в unpack/prepare. Обёртка клиента задаёт `umask 002`, чтобы
проверки configure от root не оставляли блокировки, недоступные группе portage.
Это ограничено процессами distcc и не меняет umask установщика пакетов.
Helper, эмулятор и x86_64 backend не
попадают в итоговые образы. Состояние компилятора не меняет compile flags rootfs.
По завершении runner закрывает свой server; при ошибке checkpoints и уже
установленные Gentoo пакеты остаются для повторного запуска.

`compiler-server.log` и `pipeline-offload.log`, если stdout перенаправлен туда,
лежат в work_dir; обычные журналы этапов остаются в `logs/`.
Для длительного запуска на ПК с systemd user manager можно использовать:

```sh
systemd-run --user --unit=vermeer-gentoo-build \
  --property=WorkingDirectory="$PWD" \
  /usr/bin/python3 "$PWD/scripts/run-gentoo-offload.py" all
journalctl --user -u vermeer-gentoo-build -f
```

## Пределы ускорения

Configure, Portage dependency resolution, linking и некоторые compiler modes
остаются под QEMU. Пакеты с RESTRICT=distcc и неподдерживаемые distcc вызовы
исполняются локальным ARM компилятором. Это ускорение source build, а не
обещание конкретного времени всей сборки и не переход на готовые binpkg.

На текущем ПК проверены одинаковые объекты C/C++, их запуск, настоящий TCP
transport между ARM клиентом и x86 server, а также сборка/установка/запуск
`sys-apps/which` обычным Portage. Полная KDE Gentoo ещё собирается; эти проверки
не заменяют загрузку итоговых образов на телефоне.
