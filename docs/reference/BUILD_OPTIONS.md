# Параметры и границы

config.example.json — схема рабочего конфига. arch только aarch64; libc glibc/musl;
init systemd/openrc/runit/none; distro — metadata и инструкция упаковки, не скрытый
способ собрать base OS. cross_compile — настоящий prefix исполняемых gcc/g++/ar/readelf;
sysroot — отдельный target SDK; libdir lib или lib64 проверяется по профилю.

source_dir/build_dir/output расположены ниже корня проекта. jobs положительное.
components — верхние компоненты; зависимости разрешает recipes.py.
qt_host_path задаёт matching host Qt tools. Config не исполняется shell'ом.
Личные local configs и private/output/build ignored Git. В build --plan видны
разрешённые параметры без скачивания/сборки. Для всех CLI смотрите --help.

Отдельный `gentoo-image.example.json` описывает полную Gentoo. `root_image_mib` и
`home_image_mib` — начальные размеры файловых систем образов, не размеры будущих
разделов; `boot_mib` — логический объём FAT32 image. `disable_modem=false` — общий
вариант для исправного аппарата. Личный `config.gentoo-image.local.json` имеет
приоритет при запуске без --config и не публикуется. Checkpoints привязаны к
точному config; изменение ABI/source требует отдельного work_dir.
