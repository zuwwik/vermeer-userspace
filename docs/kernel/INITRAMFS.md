# Generic initramfs

Основной путь — `./build-gentoo.sh finalize`. Он устанавливает точные modules
нового Btrfs kernel set, выполняет target `depmod`, затем dracut с
`--no-hostonly --no-hostonly-cmdline --no-kernel --add btrfs --kver <kernelrelease>`
в ARM64 Gentoo. В этом kernel set загрузочные UFS/QMP/SD/Btrfs/regulator drivers
обязаны быть встроены: finalize проверяет config. Поэтому initramfs не включает
сотни ненужных модулей и firmware GPU/DSP. После switch_root их загружает Gentoo.
Список `lsinitrd` сохраняется в рабочем каталоге. Размер проверяется: больше0,
не более128MiB.

User namespace не разрешает mknod на ПК. Dracut запускается с его штатным
`DRACUT_NO_MKNOD=1`, затем kernel `usr/gen_init_cpio` создаёт маленький newc archive
с /dev/console/null/kmsg/random/urandom. Он добавляется перед сжатым dracut archive.
Это [штатный формат нескольких CPIO members](https://www.kernel.org/doc/html/latest/driver-api/early-userspace/buffer-format.html);
device nodes создаёт ядро при распаковке в RAM, а не скрипт на накопителе ПК.

Generic образ должен содержать udev, blkid/root resolver, switch_root, загрузочную
ФС и отсутствующие built-in драйверы хранения. Если driver built-in, отдельного
`.ko` в образе не будет: проверяйте kernel.config. Проверьте сжатие и отсутствие
жёсткого root= текущей Nura. Root задаётся UUID новой ФС в ESP boot.env.

U-Boot0c91580, проверенный на Nura, вызывает `booti kernel - dtb`.
Закреплённый U-Boot `5bcd0f19d955` включает version2/initramfs из `03e3efdf`: отдельную ограниченную
загрузку, сохранение **размера initramfs**, SHA256 и передачу `addr:size` в booti.
Загрузка установленной Gentoo с generic initramfs проверена на телефоне.
Адреса получает LMB allocator, а не конфигурация чужого планшета.

Для другого подготовленного root chroot есть вспомогательный
`scripts/build-initramfs.sh ROOTFS RELEASE`. Передавайте **точный** kernelrelease
своего набора. Этот helper требует root и уже работающий ARM64 binfmt; основной
runner использует изолированные namespaces без host root.

Документация: [dracut](https://dracut-ng.github.io/dracut-ng/),
[booti](https://docs.u-boot.org/en/latest/usage/cmd/booti.html).
