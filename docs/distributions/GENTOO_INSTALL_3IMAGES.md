# Основная установка: чистая Gentoo и три компактных img

Это актуальный вариант по `Gentoo install.md`: одна Gentoo Desktop, без переноса
личных настроек KDE из Nura. Предыдущий вариант Mobile/Desktop остаётся отдельной
инструкцией. [План и контрольные точки](../../BUILD-PLAN.md).

## Размеры разделов и размеры файлов

| Назначение | Будущий раздел | Планируемый объём | ФС в установочном образе |
|---|---|---|---|
| Linux Boot | /dev/sda30, GPT name esp | 1GiB | FAT32, 1GiB логически |
| Gentoo Root | /dev/sda31, GPT name root | по своей разметке | Btrfs, до12GiB, затем resize |
| Gentoo Home | /dev/sda32, GPT name home | по своей разметке | Btrfs, первоначально512MiB |

Это пример целевых разделов, а не требование к их объёму. На проверяемом аппарате
Root уже находится на `/dev/sda31`, Home — `/dev/sda32`. Их создание и прошивка
не выполняются сборщиком. GPT name и метка файловой системы — разные вещи.

Итоговые `linux_boot.img`, `gentoo_root.img`, `gentoo_home.img` имеют формат
**Android sparse**: нулевые области не занимают полный логический размер в файле
и не передаются как гигабайты нулей. Фактический размер Root зависит от KDE,
Flatpak runtimes и пакетов; цель8–12GiB не подменяется гарантией до измерения.
Home с новым пустым аккаунтом будет значительно меньше своего будущего раздела.

В новой Gentoo одноразовая `vermeer-grow-filesystems.service` сверяет UUID и
расширяет только Btrfs `/` и `/home` командой `btrfs filesystem resize max`.
Она **не меняет GPT**, не форматирует разделы и не увеличивает FAT32.
После успеха пишет `/var/lib/vermeer-firstboot/resized`.

## 1. Инструменты на ПК и источники

Нужны QEMU static user, util-linux unshare, newuidmap/newgidmap с subuid/subgid,
Python, GnuPG и ключи Gentoo, tar/xz, btrfs-progs >=7.1 с `mkfs.btrfs --rootdir --subvol --compress`,
dosfstools, mtools, android-tools (`img2simg`, `simg2img`), ARM64 cross GCC/binutils
для kernel/U-Boot, make/flex/bison/bc/openssl headers.
Для source-built Go bootstrap нужен уже установленный host Go>=1.24.6.
На текущем ПК протестированы namespace с несколькими UID, ARM64 chroot и GCC.
Если `mcopy` отсутствует, images собирает закреплённый GNU mtools локально в
`build/host-tools`, без установки пакетов на ПК. Для извлечения lzip нужен bsdtar.
Сборщик также собирает из проверенных исходников btrfs-progs 7.3, если системный
mkfs старее 7.1. В 7.0 была ошибка маркировки несжимаемых extents при `--compress`:
[upstream #1135](https://github.com/kdave/btrfs-progs/issues/1135).
Zstd включён при заполнении образа; проверяются метаданные и контрольные суммы
данных. FAT32 создаётся с логическим сектором 4096 байт для UFS этого телефона.

```sh
cd /home/vomly/Vermeer-build-rootfs-files
./build-gentoo.sh plan
./build-gentoo.sh status
```

Общий пример — `gentoo-image.example.json`. Перед своей новой сборкой скопируйте
его в `config.gentoo-image.local.json` (ignored Git, автоматически выбирается runner)
либо другой local JSON и укажите `--config`. Не меняйте work_dir у уже
подготовленного rootfs случайно: checkpoints относятся к конкретному дереву.
Исходники аппаратных компонентов закреплены в sources.lock.

Ссылка stage3 от01.11.2026 из исходного текста возвращает404. Скрипт получает
текущий подписанный ARM64/systemd index из
[официального каталога Gentoo](https://distfiles.gentoo.org/releases/arm64/autobuilds/),
проверяет его, затем detached signature самого архива. ASCII keyring сначала
преобразуется в binary keyring через `gpg --dearmor`, после чего применяется gpgv.
Выбранный URL, размер и SHA512 записываются в state.json; повторная распаковка
проверяет тот же архив. В текущей сборке выбран stage3 от22.11.2026.

```sh
./build-gentoo.sh fetch
./build-gentoo.sh extract
./build-gentoo.sh probe
```

Probe должен показать `aarch64`, `aarch64-unknown-linux-gnu`, uid0 **в namespace**.
Это проверено на ПК. Сам ПК остаётся x86_64 с прежней системой.

Полная source build KDE под QEMU занимает много времени. Для закреплённого
Gentoo GCC предусмотрено [ускорение компиляции на ПК](../build/COMPILER_OFFLOAD.md);
оно не переносит host библиотеки в ARM64 rootfs и не включает binpkg.
Для текущей сборки подготовлен [native worker на телефоне](../build/NATIVE_GENTOO.md):
`./continue-gentoo.sh` продолжает его и автоматически возвращает сборку на ПК
для создания образов; `./continue-gentoo.sh status` показывает актуальную очередь.

## 2. Изолированный ARM chroot

Runner создаёт user/mount/PID namespaces, собственный binfmt_misc с QEMU и
временные `/proc`, `/run`, `/dev/shm`. Числовые владельцы сохраняются с помощью
subordinate IDs. Host `/dev/shm` не удаляется и не перенастраивается.
Private devpts/ptmx нужны для Portage PTY с отдельным UID; терминалы ПК не меняются.
Проверенный современный static QEMU скачивается по SHA из host-tools.lock, в
итоговом rootfs его нет. [Подробности](../build/QEMU_CHROOT.md).
Специальные stage3 `/dev/console`/`null` не извлекаются на host filesystem:
в chroot используются bind devices, при загрузке — devtmpfs нового ядра.

```sh
./build-gentoo.sh shell
```

Из shell можно продолжать Portage/редактирование. Выход `exit` закрывает shell
и снимает только временные mounts этого namespace. Дерево rootfs и логи остаются.
Проект доступен внутри chroot как `/opt/vermeer-build-rootfs-files`.
Не копируйте весь rootfs в SDK при подключённых виртуальных mounts.

## 3. CPU, Portage и базовые настройки

У реального SM8550 в cpuinfo доступны AES/PMULL, atomics, FP16, asimddp и другие
NEON расширения; **нет SVE/SVE2**. Поэтому:

```text
COMMON_FLAGS="-O2 -pipe -march=armv8.2-a+crypto+dotprod+fp16 -mtune=cortex-a710"
VIDEO_CARDS="freedreno"
LLVM_TARGETS="AArch64 BPF"
MAKEOPTS="-j9"
ACCEPT_LICENSE="*"
```

`armv9-a` в [GCC](https://gcc.gnu.org/onlinedocs/gcc/AArch64-Options.html)
включает SVE/SVE2; имя SoC не подтверждает их доступность Linux.
`-march=native` под QEMU также не описывает телефон. CHOST исходного stage3
сохраняется. Ваши пять зеркал и ACCEPT_LICENSE перенесены в make.conf.
Обычный runner собирает один пакет, при distcc разрешены два независимых пакета;
внутри пакета разрешено9 jobs.
Для Mesa включены Freedreno/Turnip, OpenGL/GLES и Vulkan; ненужный этим драйверам
LLVM выключен. GLES выбирается Gentoo ebuild через `opengl`, отдельного USE=gles2
в проверенной версии нет. Это не отключает аппаратное ускорение Adreno или Iris.
LLVM может требоваться отдельным пакетам и инструментам; его отключение в Mesa
относится к графическому backend. Компилятор Rust устанавливается через rust-bin,
а приложения на Rust собираются из исходников. Go bootstrap также производится из исходников.

```sh
./build-gentoo.sh configure
```

Configure выполняет emerge-webrsync, читает новости, выбирает доступный
ARM64/glibc Plasma/systemd профиль по актуальному списку, настраивает
`Europe/Kyiv`, локаль `en_US.UTF-8`, hostname `gentoo-vermeer` и пользователя
`zuwwiks` UID1000. Часовой пояс не является значением `eselect locale`.
Пароли берутся из локального `private/gentoo-passwords.json` в виде hashes;
в Git их нет. Sudo для wheel требует пароль, NOPASSWD не включается.

Для собственного набора создайте этот JSON с ключами `root`/`user`, используя
`openssl passwd -6` интерактивно, и mode0600. Не помещайте plaintext/password hashes
в публичный config. В текущем локальном комплекте заданы запрошенные владельцем
пароли, без публикации их в документации.

## 4. KDE, программы и Flatpak

```sh
./build-gentoo.sh packages
./build-gentoo.sh flatpak
```

Packages обновляет @world и устанавливает Plasma, SDDM/Breeze, Gwenview, Firefox-bin,
Dragon, Ark, unrar, Git, Kate, Dolphin, Plasma System Monitor, KCalc,
qBittorrent, sudo/nano/fastfetch, NetworkManager/BlueZ, PipeWire/WirePlumber,
wireless-regdb и developer dependencies аппаратной поддержки.
[Firefox-bin доступен для ARM64](https://packages.gentoo.org/packages/www-client/firefox-bin).
Пакеты должны проходить обычный Portage dependency/USE resolver; скрипт не
отключает collision-protect и не маскирует ошибки сборки.
Используются `--usepkg=n --getbinpkg=n`; Firefox остаётся firefox-bin.
qBittorrent/libtorrent-rasterbar и zram-generator точечно разрешены с ~arm64.
Личный modem-off профиль отключает в NetworkManager также зависимый от модема
Bluetooth DUN. BlueZ, Bluetooth audio/input и PipeWire bluetooth остаются включены.
Stock PipeWire собирается без своего libcamera plugin: этот plugin принадлежит
собранному BSP и устанавливается отдельным ebuild с нужной libcamera.

Telegram Desktop, EasyEffects, QMLKonsole и Obsidian устанавливаются system Flatpak
из Flathub с проверкой `remote-info --arch=aarch64`. App IDs: `org.telegram.desktop`,
`com.github.wwmm.easyeffects`, `org.kde.qmlkonsole`, `md.obsidian.Obsidian`.
Если нужной ARM64 ветки нет, этап останавливается;
он не подставляет x86_64 пакет молча. Пользовательские данные приложений не копируются.

На x86_64 ПК нужны host Flatpak и Bubblewrap. Скачивание выполняется native
инструментами непосредственно в `root-tree/@/var/lib/flatpak` через
`FLATPAK_SYSTEM_DIR`; установка приложений на самом ПК не меняется.
Это исключает неподдерживаемые namespace-вызовы Bubblewrap под QEMU.
На ARM64 worker используются инструменты внутри целевого chroot.

Proprietary `app-arch/rar` не имеет подтверждённой ARM64 версии в проверенном
дереве. Ark/unrar дают распаковку RAR; создание RAR этим не обещается.
Dhcpcd устанавливается как инструмент, но отдельная DHCP-служба не включается
одновременно с NetworkManager. SDDM, NetworkManager, BlueZ и SSH включаются,
автоматического входа в KDE нет. Личных KWin/Plasma настроек Nura в rootfs нет.

Zram настроен на12288MiB логического объёма с lzo-rle; физическая память расходуется
по мере заполнения. После загрузки проверять `zramctl` и `swapon --show`.

## 5. Ядро, SDK, аппаратные компоненты

```sh
./build-gentoo.sh kernel
./build-gentoo.sh sdk
./build-gentoo.sh bsp
./build-gentoo.sh waydroid
./build-gentoo.sh firmware
```

Старый Image #16 не содержит Btrfs. Kernel собирает отдельный профиль с built-in
Btrfs/devtmpfs, новым release, matching modules, v4l2loopback и UAPI.
Общий `disable_modem=false` оставляет модем включённым. На личном телефоне с
повреждённым EFS локальный config задаёт true: отключаются MPSS и cellular IPA
в выходном DTB, как в рабочем личном #16; служба ModemManager маскируется.
Исходный публичный DTS остаётся modem-on; ADSP/CDSP/GLINK/FastRPC/TEE не отключаются.

SDK берёт headers/libs из подготовленной Gentoo, добавляет UAPI своего ядра и
собирает BSP **на ПК внутри ARM chroot через QEMU**. Используется target GCC,
matching target Qt host tools запускаются через QEMU. Не копируются native musl
бинарники с Nura. Для быстрого чистого cross-build вне chroot есть отдельный
`build.sh`, описанный в [QUICK_START](../build/QUICK_START.md).

BSP включает native fingerprint/TEE, libfprint, libcamera+matched SPA, camera bridge,
SSC/libssc/proxy, UCM/topology, haptics, Iris VAAPI, power/udev helpers. Полные
таблицы файлов/служб — в [reference](../reference/FILE_MANIFEST.md).
Публичные компоненты устанавливаются сгенерированными ebuild, приватные входные
данные — отдельным проверяемым installer. Factory данные не перезаписываются.
При очистке source cache перед созданием образов сохраняются проверенные
локальные BSP distfiles: их ebuild имеют RESTRICT=fetch и используют эти архивы
для повторной установки. Обычные скачиваемые distfiles и временные сборки удаляются;
Portage metadata и world сохраняются.

`waydroid=true` добавляет Waydroid 1.6.3-r1, LXC, native SSC-мост и проверенные
Android 13 ARM64-only VANILLA/MAINLINE образы из `waydroid-images.lock`.
Этап `waydroid` сверяет SHA256 архивов и распакованных образов; контейнер на ПК
не запускается. При первом старте служба `vermeer-waydroid-setup` создаёт
конфигурацию, ставит Codec2/камеру/gralloc в overlay и сохраняет резервные копии.
Личные данные Android не входят в образ rootfs. Для системы без контейнера
задайте `waydroid=false` и используйте отдельный `kernel_set` без суффикса `-waydroid`.

Вариант `kernel-btrfs-waydroid` включает legacy iptables и traffic control,
нужные Android netd. Во всех вариантах версия ядра — `7.2.0-vermeer-stable`;
Image, DTB и модули необходимо брать из одного согласованного набора.
Host использует свой nftables; установщик не очищает его правила. PipeWire
собирается с `gstreamer`, поскольку мост камеры использует `pipewiresrc`.
Сокет датчиков настраивается под UID из config и `wayland-0`; при другом имени
дисплея измените `/etc/systemd/system/vermeer-waydroid-sensors.service.d/session.conf`.

Android использует Iris для H.264/VP9 Profile 0 decode и H.264 encode.
Остальные форматы сохраняют программные реализации Android; native Linux
сохраняет собственный VA-API. Проверены параллельные аппаратные сеансы Linux и
Android, все три камеры и реальные события пяти датчиков. Совместимость каждого
стороннего приложения отдельно не гарантируется. Больше деталей — в
`/usr/local/share/vermeer-waydroid/README.md` установленного BSP.

Текущий аппаратный export уже сохранён в `private/phone-hardware`:596 файлов,
без биометрических шаблонов и SSH-ключей. Он содержит проверенный профиль/firmware
из реально используемых путей, не выбирает слот по старому имени каталога.
Не публикуйте его. Скрипт `scripts/export-private-hardware.py` можно запустить
через root SSH на **этом же** настроенном Vermeer для повторного capture.

Локальный export подготовьте до sdk. После bsp этап firmware закрепляет
сохранённые файлы (в текущем наборе170), включая рабочие ADSP/CDSP и
GPU SQE/GMU; проверяет SHA256 и удаляет общий `sys-kernel/linux-firmware`, если
он попал в рабочую копию раньше. Обновления регуляторной базы Wi-Fi остаются
за `net-wireless/wireless-regdb`. Перед finalize и созданием img firmware
повторно сверяется с локальным снимком; неподходящий или неполный набор
не заменяется общим пакетом.

## 6. Финализация и U-Boot

```sh
./build-gentoo.sh finalize
./build-gentoo.sh uboot
```

Устанавливаются matching modules, depmod/ldconfig, generic dracut initramfs,
UUID/fstab, fastrpc state permissions, user camera/audio units, первое расширение
Btrfs. В Home идёт только новый домашний каталог аккаунта; настройки из Nura
не переносятся. Machine-id и host SSH keys генерируются заново при загрузке.
PipeWire/WirePlumber, камера и audio hotplug включаются offline только для
`zuwwiks`, с учётом unit aliases. Глобальный автозапуск для greeter SDDM не
добавляется: он не должен конкурировать за ALSA/Bluetooth/камеры с рабочей сессией.
После ldconfig проверяются реальные runtime-зависимости BSP через target ldd;
пропавшая библиотека останавливает финализацию. Это проверка ABI/поиска библиотек,
не проверка аппаратуры на ПК. Перечень установленных пакетов сохраняется в
рабочем каталоге и `/usr/share/vermeer-build/build.json` вместе с source pins.
Временные Portage build/cache файлы очищаются, база Portage/world сохраняется.

Новая ветка U-Boot `vermeer-gentoo-images` добавляет ESP config version2:
хеш initramfs, ограниченную загрузку в уже выделенный LMB ramdisk buffer,
сохранение размера и передачу `booti kernel initrd:size dtb`. Version1 остаётся
для прежнего Linux без initrd. UFS/power/USB host настройки при этом не меняются.
Android/slot switching в меню не добавляются.
Образы U-Boot хранятся отдельно от трёх файловых образов и автоматически не прошиваются.
Новый handover с Gentoo ещё требует теста на телефоне.

## 7. Образы и проверка

```sh
./build-gentoo.sh images
```

Mtools берётся с ПК либо собирается локально. Скрипт создаёт ФС **только в новых обычных
файлах** рабочего каталога, использует Btrfs root subvolume `@` и FAT32 ESP,
проверяет Btrfs/FAT readonly tools и UUID через blkid, конвертирует img2simg.
Результат — `build/gentoo-image/images/{linux_boot,gentoo_root,gentoo_home}.img`,
`manifest.json`, `SHA256SUMS`. До успешного этапа images файлов для прошивки нет.
Все размеры expanded/sparse записываются отдельно.

Текущий стабильный U-Boot требует GPT name `esp`. Новые образы с config version2
требуют собранный U-Boot с initrd поддержкой. Не прошивайте их поверх текущей Nura
до создания/проверки новых разделов и резервного копирования.
Убедитесь, что `fastboot getvar partition-size:ИМЯ` не меньше expanded image size,
а имена GPT соответствуют вашим новым разделам. Здесь нет автоматического flash.

Только **после** резервного копирования, создания своих будущих разделов и сверки
GPT names/размеров, ручной пример для имён `esp`, `root`, `home`:

```sh
fastboot getvar partition-size:esp
fastboot getvar partition-size:root
fastboot getvar partition-size:home
# Проверьте значения по expanded_bytes из manifest.json перед следующими командами.
fastboot flash esp build/gentoo-image/images/linux_boot.img
fastboot flash root build/gentoo-image/images/gentoo_root.img
fastboot flash home build/gentoo-image/images/gentoo_home.img
fastboot boot output/gentoo-image-kernel/u-boot/boot-embedded-dtb.img
```

Это пример штатного Fastboot, не команда U-Boot Fastboot. Если GPT names другие,
сначала сверьте их заново; номер `/dev/sda31` не является Fastboot partition name.
Текущий старый Root этими командами будет заменён, поэтому до готовности новой
разметки и копий их не выполняйте. Слоты пример не переключает. Для постоянной
установки U-Boot B есть отдельные boot_b/vendor_boot_b; первый тест временный.

## Продолжение и пределы проверки

`status` показывает completed phases. `all` запускает недостающие этапы по порядку,
с отдельным журналом каждого этапа в `build/gentoo-image/logs/`.
Ошибка оставляет дерево и логи. `--redo` повторяет выбранный этап и снимает
checkpoints последующих результатов, сохраняя сами файлы. Предыдущие
image files сначала надо сохранить/убрать из images: скрипт не затирает их молча.
При изменении ABI/source/config используйте новый work_dir либо явно пересмотрите
checkpoint; не продолжайте несовместимую сборку поверх старого SDK.

Для изменений **подготовленного** rootfs: `./build-gentoo.sh shell`, внесите
изменения, `exit`; затем `./build-gentoo.sh finalize --redo` и `./build-gentoo.sh all`.
Уже выпущенные images сохраните в отдельный каталог до повторения images. Не
повторяйте extract поверх настроенной системы. При изменении source/ABI пересоберите
SDK/BSP в отдельном варианте; смена libc — отдельная сборка.

Наличие нового образа не заменяет тест его загрузки. Gentoo уже проверяется на
Vermeer; актуальные функциональные результаты находятся в
[таблице поддержки](../reference/HARDWARE_STATUS.md). Для каждого нового образа
проверяются boot/mount, touch/audio/Wi-Fi, FP, камеры, SSC/VAAPI и suspend/reboot.
[Проверки](../hardware/README.md) и `verify.sh` дают команды.

## Настройки и обновления после проверок Gentoo

SDDM использует Qt Virtual Keyboard и масштаб 3, Plasma Keyboard — короткую
вибрацию через feedbackd. Установлены QMLKonsole (Flatpak) и собственная
пропатченная Plasma Camera. Для старта FOD в KDE 6.7 применяется версия патча,
соответствующая исходнику KScreenLocker, и устанавливается desktop-файл overlay.
PowerDevil блокирует сессию перед гашением экрана кнопкой питания.

Ядро включает WireGuard, TUN, IPv4/IPv6 policy routing, XFRM/IPsec и PPP/L2TP.
Устанавливаются wireguard-tools, OpenVPN и плагин OpenVPN для NetworkManager.
Проверен зашифрованный WireGuard-туннель с IPv4 и IPv6 между двумя изолированными
network namespace. Подключение к внешнему VPN зависит от настроек провайдера.

Power Profiles Daemon получает backend для CPU и отдельное действие для Adreno
на Vermeer. Balanced использует schedutil и динамический GPU. Performance
выбирает штатные максимумы CPU и governor performance у GPU. Power-saver
сохраняет schedutil, ограничивая только большие CPU-кластеры до 1,79/1,84 ГГц;
малые ядра и динамическое управление GPU сохраняются. Напряжения и термозащита
не меняются. Детали и ограничения измерений — в
[управлении питанием](../hardware/POWER_MANAGEMENT.md).

При обычной повторной сборке Portage использует `COMMON_FLAGS`, `CFLAGS` и
`CXXFLAGS` из `/etc/portage/make.conf`. Текущий preset:
`-O2 -pipe -march=armv8.2-a+crypto+dotprod+fp16 -mtune=cortex-a710`.
`package.env` и ebuild могут задавать исключения; Rust/Go имеют собственные
настройки, CFLAGS сами по себе не превращаются в RUSTFLAGS/GOFLAGS.

Для обновления готовой системы сначала выполните `emerge --sync`, затем
`emerge --pretend --verbose --update --deep --newuse @world` и проверьте план.
`emerge --update --deep --newuse @world` не выполняет пустую пересборку всей базы.
Та же версия пересобирается, если это необходимо после ABI/USE изменения или
для нового локального патча. Перенос собственного результата `quickpkg` с
нативного build-worker не является скачиванием стороннего готового дистрибутива;
сохраняйте список исходников, USE/ABI и контрольные суммы своего cache.
Не копируйте всю живую `/etc` и пользовательский home в публичный образ:
там могут быть Wi-Fi credentials, SSH keys и fingerprint templates.
