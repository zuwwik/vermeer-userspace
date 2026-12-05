# Gentoo Desktop: glibc, systemd, KDE Wayland

Основной автоматизированный вариант теперь описан в [Gentoo и три образа](GENTOO_INSTALL_3IMAGES.md).
Эта дополнительная инструкция описывает самостоятельную установку.
Цель — отдельный rootfs `gentoo_desktop`, не переделка работающей Nura. Эта
инструкция подготовлена по аудиту устройства; фактическая загрузка Gentoo пока
**Not tested**. Сначала соберите rootfs в каталоге/образе на ПК. Не меняйте GPT
и не форматируйте `/dev/sda31` для проверки инструкции.

## 1. Stage3 и рабочее место

Выберите ARM64 **little-endian** desktop-systemd stage3 в
[официальном каталоге](https://distfiles.gentoo.org/releases/arm64/autobuilds/).
Имена текущих архивов меняются: возьмите tar.xz, его DIGESTS и опубликованную
подпись из одного каталога. Не берите `aarch64_be` и x86_64.
На доверенной Gentoo установите `sec-keys/openpgp-keys-gentoo-release`, проверьте подпись
официальным release keyring и соответствующую SHA512/BLAKE2 запись DIGESTS.
Не считайте SHA256 из того же недоверенного скачивания проверкой подлинности.

Пример проверки, если подпись опубликована отдельным файлом `DIGESTS.asc`:

```sh
gpg --dearmor < /usr/share/openpgp-keys/gentoo-release.asc > gentoo-release.gpg
gpgv --keyring ./gentoo-release.gpg \
  stage3-arm64-desktop-systemd-DATE.tar.xz.DIGESTS.asc \
  stage3-arm64-desktop-systemd-DATE.tar.xz.DIGESTS
```

Проверьте реальные имена keyring (`qlist sec-keys/openpgp-keys-gentoo-release`) и формат
подписи: для clearsigned DIGESTS передавайте один подписанный файл. `DATE` —
местозаполнитель. После успешной подписи сравните строку хеша архива с `sha512sum`.

```sh
sudo mkdir -p /mnt/gentoo-desktop
sudo tar xpf stage3-arm64-desktop-systemd-DATE.tar.xz \
  --xattrs-include='*.*' --numeric-owner -C /mnt/gentoo-desktop
```

Это извлечение в подготовленный **пустой** каталог, не команда форматирования.
Настройте [QEMU/chroot](../build/QEMU_CHROOT.md). Не копируйте `/etc` Nura.

## 2. Portage и профиль

В ARM64 chroot:

```sh
source /etc/profile
emerge-webrsync
eselect profile list
portageq envvar CHOST
```

Выберите доступный arm64 desktop/plasma systemd профиль **по выведенному имени**,
не по номеру из чужой системы. Не меняйте CHOST существующего stage3 вручную.
В `/etc/portage/make.conf` задайте умеренные `MAKEOPTS="-j4"`, `VIDEO_CARDS="freedreno"`,
`COMMON_FLAGS="-O2 -pipe -march=armv8-a"`. Для универсального ARM64 пакета не
используйте `-march=native` x86_64. `-mcpu=cortex-x3` не является общим профилем
для всех разных ядер CPU SM8550.

В `/etc/portage/package.use/vermeer`:

```text
media-libs/mesa wayland vulkan opengl -llvm
kde-plasma/plasma-meta systemd -elogind bluetooth networkmanager sddm virtualkeyboard
media-video/pipewire sound-server pipewire-alsa bluetooth
```

USE проверены по локальному Portage; перед применением другой версии выполните
`emerge -pv`. Не включайте глобально несуществующий `vaapi` для всех пакетов.
Видео обслуживает отдельный qcom-va-driver и Iris, не сам факт `USE=vulkan`.

```sh
emerge --ask --verbose --update --deep --newuse @world
emerge --ask kde-plasma/plasma-meta gui-apps/sddm \
  net-misc/networkmanager net-wireless/bluez media-video/pipewire \
  media-video/wireplumber media-libs/alsa-ucm-conf \
  sys-fs/btrfs-progs sys-kernel/dracut sys-apps/zram-generator \
  media-libs/libva dev-util/vulkan-tools
```

В сборочном SDK дополнительно нужны dev-пакеты из
[списка зависимостей](../build/DEPENDENCIES.md). Зарезервируйте достаточно места
для Portage/Qt. Создайте пользователя `zuwwiks`, задайте пароль, настройте sudo
по штатному руководству Gentoo. Не переносите shadow/passwd/SSH keys с телефона.

## 3. Аппаратная поддержка

Сделайте отдельный SDK из этого ARM64 rootfs и выполните cross-сборку BSP на ПК.
Перед полным графом проверьте `./build.sh --plan`. При недостающей библиотеке
установите её в SDK через target Portage, затем создайте новую SDK/build-копию.

Установите BSP через [Gentoo overlay](../../packaging/gentoo/README.md) либо
[проверяемый ручной установщик](../build/INSTALLATION.md). Нельзя одновременно
оставить Portage владельцем штатной libcamera и молча заменить её файл другой
версией. Generator создаёт отдельные пакеты с реальными category/name/SLOT
для libcamera/libfprint/iio-sensor-proxy и метапакет vermeer-bsp. Сначала оцените
план emerge, требуемые USE/ABI и зависимости desktop; см. ограничения overlay.

Скопируйте личные firmware/profile по [FIRMWARE](../kernel/FIRMWARE.md),
а Goodix TA и readonly-калибровку — по [FINGERPRINT](../hardware/FINGERPRINT.md).
Это не содержимое Git и не биометрические шаблоны. Выбор ADSP B на нашем аппарате
не означает, что у другого владельца исправна именно B.

## 4. Службы и графический вход

```sh
systemctl enable NetworkManager bluetooth sddm
systemctl enable fstrim.timer
```

PipeWire/WirePlumber запускаются **в пользовательской сессии**, не как root-аудио
сервер. D-Bus activation обслуживает iio-sensor-proxy и fprintd. FastRPC запускают
события устройства. Не включайте все найденные units подряд.
Включение камеры: `systemctl --user enable --now vermeer-camera-compat.service`.
PowerDevil нужен для блокировки/питания. В SDDM выберите Plasma (Wayland).
Проверьте экранную клавиатуру: Plasma virtualkeyboard и Qt virtual keyboard;
не делайте успешный вход зависимым только от отпечатка. Оставьте рабочий пароль
и штатный Gentoo PAM; [KDE-патч](../hardware/FINGERPRINT.md) зависит от версии.

## 5. Загрузка и первая проверка

Установите общий Btrfs kernel set в оба rootfs; соберите generic initramfs и
проверьте `lsinitrd`. Заполните Desktop fstab из
[BTRFS](../system/BTRFS.md) своими UUID. Kernel/DTB/initrd храните на FAT32
`linux_boot`; не заменяйте текущий ESP/boot.env до проверки нового U-Boot профиля.
Прежний Nura U-Boot `0c91580` ещё не загружает initrd. Закреплённый
`5bcd0f19d955` включает version2/initramfs из `03e3efdf` и проверен при загрузке
установленной Gentoo на телефоне. Это не подтверждает загрузку каждого нового
полного rootfs-образа. [BOOT_MENU](../bootloader/BOOT_MENU.md) описывает различия.

Первая загрузка: serial/USB console, журнал сохранять на ПК, проверить root mount,
Wi-Fi, DRM, touch, audio, SSC, камеру, затем Waydroid. Выполните `./verify.sh`.
Проверяйте каждый реальный сценарий из аппаратной страницы, отдельно suspend/
resume и выключение без USB. Только после этого ставьте Working в таблице Gentoo.
