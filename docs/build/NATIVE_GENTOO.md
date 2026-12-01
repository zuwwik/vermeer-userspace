# Нативная сборка Gentoo на телефоне и продолжение работы

Основной набор по-прежнему находится на ПК в `Vermeer-build-rootfs-files`.
Для ускорения этапов packages/flatpak подготовлена отдельная ARM64 рабочая
копия на телефоне: `/var/tmp/vermeer-gentoo-build`. Работающая система телефона
используется как host для chroot; её пакеты, загрузочные разделы и разметка
не меняются этой сборкой.

## Как распределяется работа

Portage, configure, preprocessing, linking и Rust/Go работают нативно на ARM64.
Distcc отправляет отдельные C/C++ файлы matching GCC16.2.1 на ПК и допускает
локальные задания на телефоне (по умолчанию три; число можно задать через
local_slots в ignored native-worker.json). Rootfs и база установленных пакетов одни —
в рабочей копии телефона. При переносе сохранены числовые UID/GID, hardlinks,
ACL и xattrs из уже подготовленного rootfs.

После установки rust-bin @world и приложения входят в одну очередь Portage. При distcc
разрешены две независимые сборки пакетов, поэтому ожидание C/C++ задания одного
пакета позволяет выполнять другой пакет, если его зависимости уже готовы.
Обе сборки используют одну базу пакетов на телефоне; готовые объекты ПК
возвращаются туда же. Полный rootfs не синхронизируется после каждого пакета.

Проверка транспортного пути прошла: x86_64 backend скомпилировал C++ в ARM64
объект, native GCC телефона его слинковал, программа запущена на телефоне.
Проверены также соответствие compiler fingerprints и отсутствие QEMU в native
ветке runner. Это проверка сборки, а не загрузочный тест всей Gentoo на Vermeer.

Compiler server временный, работает от пользователя ПК. Для native worker
он слушает конкретный частный IPv4 адрес ПК и разрешает IP телефона.
Без native worker остаётся обычный режим localhost. Устройства должны быть
в одной доступной сети; параметры находятся в ignored native-worker.json.
SSH используется для управления и синхронизации; ключи остаются на ПК.

## Продолжить текущую сборку

```sh
cd /home/vomly/Vermeer-build-rootfs-files
./continue-gentoo.sh
./continue-gentoo.sh status
```

Первый запуск включает пользовательский systemd service `vermeer-gentoo-build`.
Если он уже работает, второй экземпляр не создаётся. Контроллер поддерживает
compiler service, ждёт native worker и после успешного завершения packages/
flatpak забирает результат на ПК. Затем автоматически продолжаются kernel,
SDK/BSP, firmware, finalize, U-Boot и создание образов. Сам контроллер ничего не прошивает.

Native worker — системный service телефона `vermeer-gentoo-native`. Он временно
блокирует suspend, имеет Nice5 и MemoryHigh8GiB. Телефон следует держать на
зарядке. При исчезновении compiler server distcc может выполнять задания
нативным GCC телефона; скорость при этом меняется.

Закрытие окна терминала не останавливает systemd service. После выключения
или выхода из сеанса ПК снова выполните `./continue-gentoo.sh` после входа.
Телефон имеет свой service и рабочую копию; наличие соединения проверяется
командой status. Если worker завершился с ошибкой, контроллер сохраняет журнал
и останавливается, вместо заявления о готовом образе.

Логи на ПК: `build/gentoo-image/pipeline-controller.log`, `compiler-server.log`.
На телефоне: `build/gentoo-image/native-pipeline.log` и `logs/*native-*.log`.
Активная копия помечена `build/gentoo-image/native-worker.json`; обычный
`build-gentoo.sh` не запускает поверх неё отдельную устаревшую сборку на ПК.

Перед обратной синхронизацией контроллер сохраняет прежнее дерево ПК в
`build/gentoo-image/native-backup/`. Оно находится вне root-tree, чтобы не
попасть в образ. Перенос сверяет configuration checkpoint, сохраняет владельцев
и обновляет только выделенное дерево сборки. Файл native-worker-last.json
содержит сведения о завершённом переносе.

После успешного packages при обычном завершении не копируются временные
каталоги `/var/tmp/portage`: установленные пакеты и их база уже находятся в
rootfs. Исходные архивы, локальный Go bootstrap и Flatpak переносятся.
Режим досрочного возврата `pc` сохраняет и незавершённые рабочие каталоги.

## Закончить сборку и получить образы

Если packages уже завершён, достаточно той же команды:

```sh
cd /home/vomly/Vermeer-build-rootfs-files
./continue-gentoo.sh
```

Она повторно не собирает завершённые этапы. Отдельно запускать rsync, kernel,
BSP или images не требуется. Телефон должен оставаться доступен по SSH до
окончания переноса; затем оставшаяся работа выполняется на ПК.

В другом терминале можно смотреть состояние и общий журнал:

```sh
cd /home/vomly/Vermeer-build-rootfs-files
./continue-gentoo.sh status
tail -n 30 -f build/gentoo-image/pipeline-controller.log
```

Выход из просмотра через Ctrl+C сборку не останавливает. Готовность означает
наличие `images` в completed и успешную проверку хешей:

```sh
cd /home/vomly/Vermeer-build-rootfs-files/build/gentoo-image/images
sha256sum -c SHA256SUMS
```

Здесь появятся Android sparse образы `linux_boot.img`, `gentoo_root.img`,
`gentoo_home.img` и `manifest.json`. Распакованные размеры файловых систем —
1 GiB, 12 GiB и 512 MiB соответственно; размеры будущих разделов не задают
размер образов. На первом запуске root/home расширяются до размера своих
разделов. Создание и проверка образов не являются проверкой загрузки телефона.

## Ошибка Bubblewrap на этапе Flatpak

Сообщение `bwrap: Failed to make / slave: Invalid argument` возникало, когда
корень chroot был обычным каталогом, а не точкой монтирования. Runner теперь
делает bind-mount этого каталога на себя внутри приватного mount namespace,
проверяет запуск Bubblewrap и после установки выполняет
`flatpak repair --system --reinstall-all`. Sandbox остаётся включённым.
После исправления достаточно повторить только flatpak: completed packages
сохраняется. В текущей рабочей копии ошибочный checkpoint Flatpak уже снят
перед повторным запуском; вручную редактировать state.json не требуется.

## Политика исходников и bootstrap

Portage вызывается с `--usepkg=n --getbinpkg=n`. Firefox остаётся запрошенным
`www-client/firefox-bin`. Telegram Desktop и EasyEffects остаются Flatpak,
как указано в исходном `Gentoo install.md`; системные пакеты собираются ebuild.
Firmware и TA — отдельные требуемые устройством данные, а не замена исходников
драйверов. Публичный kernel/DTS сохраняет модем включённым.

Общий `sys-kernel/linux-firmware` не входит в целевой набор. Перед packages
он удаляется из рабочей копии и @world, если остался после предыдущего запуска,
и маскируется повторная установка. После BSP этап firmware закрепляет только
проверенные файлы из private/phone-hardware. Export учитывает активный
firmware_class.path и включает GPU SQE/GMU, ADSP/CDSP, Iris, Wi-Fi/Bluetooth и TA.
Хеши фиксируются в `/usr/share/vermeer/firmware-manifest.json`; finalize и images
проверяют соответствие снимку и отсутствие общего пакета. Чужой firmware в образ
не подставляется при неполном export: этап останавливается.

По запросу владельца компилятор Rust берётся из `dev-lang/rust-bin` для ARM64.
Это отдельное разрешённое исключение вместе с Firefox-bin; готовые Portage
binpkg по-прежнему не включаются. Сам компилятор Rust из исходников не строится,
`dev-lang/rust` замаскирован. Приложения и библиотеки на Rust собираются из
исходников установленным rust-bin, как остальные системные пакеты.
Старый временный mask Rust>=1.93 снимается при продолжении; уже установленные
пакеты и сохранённые рабочие каталоги остаются на месте.

Go bootstrap тоже собирается из исходников на ПК существующим host Go>=1.24.6:

```sh
python3 scripts/prepare-go-bootstrap.py \
  --rootfs build/gentoo-image/root-tree/@
```

Helper проверяет Go1.27.3 по Manifest подготовленного Gentoo tree, выполняет
cross-build linux/arm64 и проверяет ELF. Продукт — локальный source-built архив
и overlay vermeer-bootstrap. На новом ПК runner запускает helper автоматически
перед приложениями; для native worker архив, overlay и repos.conf передаются
в его рабочую копию. Готовый сетевой Go bootstrap не используется.

Для досрочного возврата сборки с телефона на ПК:

```sh
./continue-gentoo.sh pc
```

Команда останавливает native worker, проверяет configuration checkpoint,
сохраняет прежнее дерево ПК и переносит текущее рабочее дерево с телефона,
включая установленное ПО и незавершённые build directories. Завершение packages/
flatpak не требуется: незавершённые этапы сохраняют прежний статус и выполняются
дальше на ПК. Во время возврата rsync не сжимает данные на телефоне. До окончания
переноса нужен SSH; после него сборка телефона остаётся остановленной.

Source-built архив хранится в `output/gentoo-go-bootstrap`, запись происхождения —
в build.json. Для нового ARM worker сначала подготовьте configure checkpoint,
matching compiler helper и Go bootstrap на ПК, затем перенесите проектные scripts,
configs/state, нужные compiler helper файлы по manifest и само root-tree через
rsync в user namespace с `--numeric-ids -aHAX`. Закрепите remote_project/host/
ssh_config/host_address/worker_address в локальном native-worker.json и запускайте
continue-gentoo.sh. Пароли, SSH keys, hardware exports в Git не добавляются.
