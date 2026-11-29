# Интерфейсы скриптов

- configure.sh: JSON-конфиг, --interactive, --libc, --sysroot, --cross-compile.
- build.sh: --config, --components (comma list/all), --arch aarch64, --libc glibc|musl,
  --init systemd|openrc|runit|none, --distro, --jobs, --sysroot, --cross-compile,
  --plan, --list, --rebuild. Скрипты scripts/build-COMPONENT.sh — те же рецепты
  с выбранным компонентом и зависимостями.
- build-kernel.sh: kernel/DTB/modules/UAPI, --btrfs, --camera-loopback,
  личный --disable-modem. Для нового варианта используйте отдельный config output.
- build-gentoo.sh: plan/status/probe/shell/all либо отдельный этап,
  --config/--redo; чистая Gentoo, kernel/BSP/U-Boot и три compact sparse образа.
  Контрольные точки и журналы остаются в work_dir.
- build-uboot.sh: --mkbootimg необязателен (по умолчанию pinned AOSP), без прошивки.
- scripts/build-initramfs.sh ROOTFS RELEASE: root/chroot/dracut, без hostonly.
- install.sh: --rootfs, --bundle (либо output из config.json), --dry-run,
  --replace-existing, --restore BACKUP. Только offline rootfs, не /.
- scripts/import-private.py: явно выбранные свои firmware inputs, SHA256,
  обновляет local tree+manifest; старые публичные packages не меняются.
- verify.sh: read-only по умолчанию, --json, --journal-hours,
  --interactive fingerprint|audio|sensors|haptics с отдельным подтверждением.

Повтор той же завершённой сборки проверяет файлы и выдаёт Up to date. Изменение
скриптов/pins/config требует --rebuild или нового output/build_dir. SDK меняйте
новой копией: хеширование всего SDK для incremental rebuild не выполняется.
После ошибки не устанавливайте частичный output без финального manifest/check-tree.

Отдельный BSP build.sh не создаёт base rootfs; для Gentoo это делает build-gentoo.sh.
Комбинация libc/init не объявляется поддержанной
только потому, что её принимает parser. Systemd интеграция автоматизирована;
OpenRC/runit lifecycle надо перенести по соответствующим страницам и протестировать.
