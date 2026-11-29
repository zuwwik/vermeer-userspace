#!/bin/sh
set -eu
if [ "$#" -ne 2 ]; then
    echo "Usage: $0 ROOTFS KERNELRELEASE (root; prepared ARM64 rootfs with dracut)" >&2
    exit 2
fi
rootfs=$(realpath "$1")
release=$2
[ "$rootfs" != / ] && [ -d "$rootfs/lib/modules/$release" ] || exit 2
[ "$(id -u)" -eq 0 ] || { echo 'chroot requires root' >&2; exit 2; }
case "$release" in *[!a-zA-Z0-9._+-]*|'') exit 2;; esac
# Cross-architecture execution requires a registered qemu-aarch64 binfmt handler.
chroot "$rootfs" dracut --force --no-hostonly --no-hostonly-cmdline \
    --add-drivers 'ufs_qcom ufshcd_core phy_qcom_qmp_ufs btrfs' \
    --kver "$release" "/boot/initramfs-$release.img"
chroot "$rootfs" lsinitrd "/boot/initramfs-$release.img"
