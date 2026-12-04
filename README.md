# Vermeer: сборка rootfs и аппаратной поддержки

Redmi K70 / Poco F6 Pro, SM8550, ARM64. Основной вариант — чистая **Gentoo glibc,
systemd, KDE Wayland**, аппаратная поддержка, ядро и U-Boot. Сборщик создаёт три
компактных Android sparse образа для Fastboot; текущую разметку телефона не меняет
и ничего автоматически не прошивает.

Начните с [плана](BUILD-PLAN.md) и [основной инструкции Gentoo](docs/distributions/GENTOO_INSTALL_3IMAGES.md).
Есть [оглавление всей документации](docs/README.md) и [карта аппаратной поддержки](docs/hardware/README.md).

Сборщик хранится в отдельной ветке `rootfs-kit` репозитория vermeer-userspace:

```sh
git clone --single-branch --branch rootfs-kit \
  https://github.com/zuwwik/vermeer-userspace.git Vermeer-build-rootfs-files
cd Vermeer-build-rootfs-files
```

```sh
./build-gentoo.sh plan
./build-gentoo.sh status
./build-gentoo.sh all
```

Общий пример: `gentoo-image.example.json`; локальный `config.gentoo-image.local.json`
автоматически имеет приоритет, либо передайте `--config PATH`. Перед своей сборкой подготовьте
локальные пароли и firmware по инструкции. Root первоначально12GiB Btrfs,
Home512MiB Btrfs, Boot1GiB FAT32. Конечные файлы sparse: их размер зависит от
занятых блоков. При первой загрузке UUID-проверенная служба расширяет Root/Home
до фактических размеров разделов. Это не создание файлов100/280GiB.

Рабочее дерево остаётся в `build/gentoo-image/root-tree/@`; его можно редактировать
через `./build-gentoo.sh shell`. Логи `all` — `build/gentoo-image/logs/`, состояние —
`state.json`. После изменения готового дерева повторите `finalize --redo`, затем
`all`; предыдущие файлы images надо заранее сохранить отдельно.

Для добавления BSP в **другой готовый дистрибутив** есть отдельный путь:

```sh
./configure.sh --interactive
./build.sh --plan
./build.sh --components haptics
./install.sh --bundle output/glibc-systemd --rootfs /mnt/gentoo --dry-run
```

Результат: `output/<libc>-<init>/rootfs/` с обычными `etc/`, `usr/`, `lib/`,
пакеты в `packages/`, `manifest.json`, `dependencies.json`, `components.json`
и зафиксированные исходники `sources.lock`. После проверки можно перенести дерево
в rootfs установщиком. Простое перетаскивание файлов не сохраняет владельцев,
ссылки и резервные копии; для существующей системы используйте `install.sh`.

На 03.12.2026 Gentoo загружена на Vermeer с ядром
`7.2.0-vermeer-rootfs-btrfs`. Проверены Wi-Fi, сенсоры, отпечаток на экране
блокировки, вибрация клавиатуры, три камеры, Bluetooth-микрофон с возвратом в
A2DP и аппаратный Iris decode/encode. Собираются проверенные локальные компоненты,
а не переносятся musl-библиотеки из Nura. Конкретные проверки и оставшиеся
ограничения находятся в [таблице аппаратуры](docs/reference/HARDWARE_STATUS.md)
и [отдельном репозитории статуса](https://github.com/zuwwik/vermeer-linux-status).
Новый образ и его загрузка отмечаются отдельно: наличие успешных тестов текущей
системы не заменяет проверку очередного установочного образа.

Публичное ядро и общий пример оставляют модем включённым (`disable_modem=false`).
На этом телефоне локальный ignored config включает личное отключение.
`--disable-modem` меняет только выходной
DTB для личного телефона с повреждённым EFS. Прошивки, калибровки, отпечатки, пароли
и ключи не входят в репозиторий. [Ограничения](docs/device/KNOWN_LIMITATIONS.md)
обязательны к прочтению перед переносом.

Лицензия собственных скриптов и документации — [MIT](LICENSE). Импортированные
конфиги/patches и компоненты сохраняют свои исходные лицензии; firmware не
становится свободной из-за помещения в личный образ.
