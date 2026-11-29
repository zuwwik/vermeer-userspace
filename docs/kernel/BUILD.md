# Ядро и модули

```sh
python3 scripts/build-kernel.py --config config.json
python3 scripts/build-kernel.py --config config.btrfs.local.json --btrfs
```

Скрипт экспортирует точный commit `kernel` из sources.lock, копирует проверенный
`configs/kernel/vermeer-stable.config`, выполняет olddefconfig, Image.gz, dtbs,
modules, modules_install и headers_install. Автор сборки — `zuwwiks`.
Нужны cross GCC/binutils, make, flex, bison, bc, openssl headers, Python, dtc,
пакеты ELF/BTF при включённых соответствующих опциях (pahole/dwarves).

Результат `output/.../kernel-stable/` либо `kernel-btrfs/`: Image.gz, полный Linux
DTB, rootfs/lib/modules/<release>, экспортированные UAPI и хеш-манифест.
Ссылки модулей на локальные build/source каталоги не экспортируются.

Профиль `--btrfs` включает BTRFS_FS, BLK_DEV_INITRD и декомпрессоры, задаёт отдельный
LOCALVERSION. Это **новый непроверенный загрузочный набор**, а не тот же #16.
UFS/QMP и загрузочная цепочка остаются из стабильного config. Модули должны
совпадать по release/vermagic с Image в обеих Gentoo-системах.

`--disable-modem` отключает MPSS и cellular IPA в **выходном** DTB; публичный DTS не меняется.
Не включайте эту опцию для исправного телефона. Перед прошивкой сравните DTB
через `dtc -I dtb -O dts`, проверьте `firmware-name` и status узлов ADSP/CDSP/MPSS.
Этот проект ничего автоматически не прошивает.

На30.11 собран набор `7.2.0-vermeer-rootfs-btrfs`: Image ARM64 помещается в
буфер декомпрессии64MiB, Btrfs/ACL встроены, Iris и v4l2loopback имеют совпадающий
vermagic, все файлы проходят SHA256 manifest. Автор сборки — zuwwiks.
Это проверка артефактов на ПК; новый набор ещё не загружался на телефоне.
