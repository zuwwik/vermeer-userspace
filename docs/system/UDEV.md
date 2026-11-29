# Устройства и права

Udev rules создают haptics symlink/uaccess, ограниченный torch доступ, camera
metadata, FastRPC group и device-triggered RPC units. Выбирайте конкретное имя
устройства/подсистему, не MODE0666 для всех video/input/tee.

```sh
udevadm info /dev/fastrpc-adsp
udevadm info /dev/input/vermeer-haptics
getfacl /dev/input/vermeer-haptics
loginctl session-status
```

Uaccess предоставляется активной локальной сессии; отсутствие прав в произвольной
rootless SSH shell не означает поломку драйвера. fastrpc — отдельная system group,
QTEE/Goodix resource node остаются root-only для fprintd transport.
Для Waydroid device cgroup/bind mounts задаются контейнером, не глобальной раздачей
доступа всему rootfs. Новые правила загружайте без беспорядочного trigger всех
подсистем; изменение permissions не требует перезапуска ADSP.
