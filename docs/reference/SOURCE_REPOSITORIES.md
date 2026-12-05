# Закреплённые исходники

`sources.lock` используется builder напрямую. Сборка экспортирует commit, не меняет
исходный checkout и проверяет pin/patch stamp. Список на момент создания:

| Компонент | Репозиторий | Commit | Дополнительный patch |
|---|---|---|---|
| vermeer-userspace | [vermeer-userspace](https://github.com/zuwwik/vermeer-userspace) | `6eee3521d61397d8cd247ad5b1e349aa324718da` | уже в источнике / нет |
| vermeer-camera | [vermeer-camera](https://github.com/zuwwik/vermeer-camera) | `11c9183782726c812f5961f6bd4ab97b7ce6b6fe` | уже в источнике / нет |
| vermeer-libcamera | [vermeer-libcamera](https://github.com/zuwwik/vermeer-libcamera) | `484458a7ceaf2762e5af41db59ecc7fd744798cc` | уже в источнике / нет |
| vermeer-audio | [vermeer-audio](https://github.com/zuwwik/vermeer-audio) | `6d094067655d44c1962d1528585c4fcd5b7936d1` | уже в источнике / нет |
| vermeer-fingerprint | [vermeer-fingerprint](https://github.com/zuwwik/vermeer-fingerprint) | `c33b7939be7f354b60aeec9081505f39cd849fe6` | уже в источнике / нет |
| vermeer-libfprint | [vermeer-libfprint](https://github.com/zuwwik/vermeer-libfprint) | `406a273bde552d976581c1123a489f63e5fe75f9` | уже в источнике / нет |
| vermeer-qtee-supplicant | [vermeer-qtee-supplicant](https://github.com/zuwwik/vermeer-qtee-supplicant) | `4516ceb3cb721eeffc54dd1d5fb467ab3a2b6b1b` | уже в источнике / нет |
| kernel | [kernel](https://github.com/zuwwik/vermeer-mainline) | `f799d37436d7c40bd838d65224d9b0b55a8f9d25` | уже в источнике / нет |
| u-boot | [u-boot](https://github.com/zuwwik/vermeer-u-boot) | `5bcd0f19d9553a99405900044eb54c6f93d240ab` | уже в источнике / нет |
| hexagonrpc | [hexagonrpc](https://github.com/linux-msm/hexagonrpc) | `da7a3742ab8d5273a281b70ee11f16fb2cb6a690` | patches/hexagonrpc-0.5-vermeer-registry.patch |
| libssc | [libssc](https://codeberg.org/DylanVanAssche/libssc) | `033e2a32095c024d6dbdfb1d4ae1db4a94be32f1` | уже в источнике / нет |
| iio-sensor-proxy | [iio-sensor-proxy](https://gitlab.freedesktop.org/hadess/iio-sensor-proxy) | `0085ddf8ecb173a1c5fcf2344aa40e561125354f` | patches/iio-sensor-proxy-3.9-initial-claims.patch |
| qcom-va-driver | [qcom-va-driver](https://github.com/radxa-pkg/qcom-va-driver) | `0980a1decf26d34c9aa71cd0a4a0d25703a7a17f` | уже в источнике / нет |
| libqcomtee | [libqcomtee](https://github.com/quic/quic-teec) | `736419e25a2036aac3292a10a93e394a90750ca3` | уже в источнике / нет |
| QCBOR | [QCBOR](https://github.com/laurencelundblade/QCBOR) | `d80c5c3f6ed0235993b7f4ca6528ee3c0c5d29d5` | уже в источнике / нет |
| pipewire | [pipewire](https://github.com/PipeWire/pipewire) | `4287f31510771fc999f8a58a024c81ca10b8d55f` | уже в источнике / нет |
| audioreach-topology | [audioreach-topology](https://github.com/linux-msm/audioreach-topology) | `d6bb205aca5f4b8fa6b2f44cf8b5f6a081cbf037` | уже в источнике / нет |
| audioreach-graphservices | [audioreach-graphservices](https://github.com/AudioReach/audioreach-graphservices) | `76d04ffb30caa1fe609b94f9f6081210cb962fc1` | уже в источнике / нет |
| libgbinder | [libgbinder](https://github.com/mer-hybris/libgbinder) | `770f4ce2a5aca0bcaf4df2ba58e21fa30e74b1bc` | уже в источнике / нет |
| libglibutil | [libglibutil](https://github.com/sailfishos/libglibutil) | `fa82adf84ba308626c4389c6e5b95bb4c12ce1d6` | уже в источнике / нет |
| v4l2loopback | [v4l2loopback](https://github.com/umlaeute/v4l2loopback) | `0f9ee86760b7f2bea174b7e3e7a1d38845da0ab4` | уже в источнике / нет |
| mkbootimg | [mkbootimg](https://android.googlesource.com/platform/system/tools/mkbootimg) | `d2bb0af5ba6d3198a3e99529c97eda1be0b5a093` | уже в источнике / нет |

Android источники/patches/support hashes отдельно закреплены в
vermeer-userspace/waydroid/{codec2,camera}/source*.lock и gralloc-source.lock.
Нативный SSC bridge опубликован исходным snapshot; его содержимое фиксирует commit
userspace. Private blobs в source pins не добавляются.
