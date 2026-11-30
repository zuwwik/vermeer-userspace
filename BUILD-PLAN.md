# Основной план: Gentoo и три образа

Актуализирован по `Gentoo install.md`. Этот вариант заменяет две Gentoo как
основную цель; документация Mobile остаётся дополнительной.

| Этап | Результат / контрольная точка |
|---|---|
| 1. План и аудит | Будущие разделы1/100/280GiB; начальные ФС1/12/0.5GiB; GPT не менять |
| 2. Stage3 | Проверенный ARM64/systemd архив, подпись Gentoo и SHA512, sources lock |
| 3. ARM chroot на ПК | Изолированные user/mount/PID namespaces, QEMU/binfmt; без изменения host /dev/shm |
| 4. База Gentoo | systemd/KDE профиль, Portage, реальные SM8550 CPU flags, locale/timezone/users |
| 5. Приложения | Plasma/Breeze/SDDM и запрошенные KDE apps, Firefox-bin, qBittorrent; Telegram/EasyEffects Flatpak |
| 6. Загрузочный набор | Btrfs kernel + совпадающие modules, DTB, UAPI |
| 7. BSP | Новый glibc SDK → native hardware builds/packages; private firmware/profile/TA/calibration отдельно |
| Firmware | Только проверенный export текущего Vermeer; общий linux-firmware удаляется, SHA256 сверяется перед img |
| 8. Rootfs проверки | PID1/ABI/libs, fstab UUID, права, services enabled; без настроек KDE из Nura |
| 9. U-Boot и три img | version2/initramfs, SHA; mkfs только файлов; компактные Android sparse .img |
| 10. Проверка телефона | отдельный согласованный boot test; flash/GPT не автоматизировать |

Подготовлены stage3/configure checkpoints, проверены glibc ARM64 haptics,
QEMU/PTY/Portage, installer dry-run/install/rollback/path guards. Идёт сборка пакетов
Gentoo. Полная Gentoo и три готовых образа **ещё не собраны**. Нельзя прошивать
partial stage. Авторитетное состояние — `./build-gentoo.sh status` и журналы.

Исходный URL stage3 от 01.11.2026 возвращает 404. Используется текущий подписанный
официальный ARM64/systemd index, выбранный архив затем фиксируется локальным lock.
На телефоне нет SVE/SVE2 в Features: `-march=armv9-a` по умолчанию включает их
в GCC. Выбран совместимый `armv8.2-a+crypto+dotprod+fp16` и tune Cortex-A710.
Это основано на реальном cpuinfo, не имени QEMU CPU.

Каждый этап должен иметь отдельный лог и checkpoint. После сбоя повторяется
конкретный этап; build log/Portage tree не удаляются до подтверждения образов.
Резерв свободного места на ПК проверять до больших сборок. Raw промежуточные
файлы имеют суммарный логический размер13.5GiB. Итоговые sparse `.img` содержат
занятые блоки; размер будет измерен после KDE/Flatpak/BSP, а не взят из размера
будущего раздела. При необходимости большего root image меняется только
`root_image_mib`, а не целевой объём раздела100GiB.

Планируемые `/dev/sda30/31/32` — адреса из ТЗ. Перед прошивкой отдельно проверить
фактические **размеры** разделов: раздел должен вмещать expanded size образа,
даже если sparse файл значительно меньше. После установки Root/Home расширятся
одноразовой UUID-проверенной службой, без изменения GPT. Файловая UUID и GPT
PARTUUID — разные значения.

Порядок команд и текущие ограничения: [основная инструкция](docs/distributions/GENTOO_INSTALL_3IMAGES.md).
