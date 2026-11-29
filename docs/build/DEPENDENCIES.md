# Зависимости сборки

Host Gentoo: git, Python>=3.11 (tar extraction filter; рекомендуются3.12–3.14),
make, meson, ninja, cmake, pkgconf, patch, ARM64 GCC/binutils выбранной libc,
readelf, crossdev при создании toolchain. Для kernel дополнительно flex/bison/bc,
openssl/elf headers и dtc; для topology host m4 и alsatplg/libatopology.
Для libcamera host Python Jinja2/PyYAML/PLY и генераторы GLib, для SSC protoc-c
соответствующей версии, для Qt matching host tools. Не все генераторы — target ELF.

Пример целевых Gentoo development dependencies (пакеты включают headers):

```sh
emerge -av dev-libs/glib dev-libs/libgudev dev-libs/protobuf-c   net-libs/libqrtr-glib dev-libs/json-c dev-libs/libyaml net-libs/gnutls   dev-libs/libgusb sys-auth/polkit x11-libs/libdrm media-libs/libva   media-libs/libjpeg-turbo media-libs/tiff dev-libs/libevent   dev-qt/qtbase:6 dev-qt/qtdeclarative:6 dev-qt/qtwayland:6
```

Проверяйте доступные USE/версии через emerge -pv. Кастомные libssc, hexagonrpc,
libgbinder/libglibutil собираются рецептами, а не предполагаются официальными
Gentoo пакетами. Их нужные GLib/QRTR/protobuf зависимости сначала должны быть
в SDK. Никакой x86_64 libglib не должна попасть в aarch64 linker path.
Полный список модулей SDK и порядок компонентов: build.sh --plan.
