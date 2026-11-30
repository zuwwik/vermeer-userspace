# ARM64 chroot на x86_64

Основной runner проверен на текущем ПК без host root:

```sh
./build-gentoo.sh extract
./build-gentoo.sh probe
./build-gentoo.sh shell
```

Нужны разрешённые unprivileged user namespaces, util-linux `unshare`,
`newuidmap`/`newgidmap` и диапазоны `/etc/subuid`/`/etc/subgid` минимум 65536 IDs.
`--map-auto --map-root-user` даёт UID0 внутри namespace и отдельные UID Portage/
нового пользователя. Настоящий host root для этого пути не нужен. Если администратор
запретил namespaces, используйте обычный root chroot; скрипт не меняет системную
политику безопасности хоста ради запуска сборки.

`scripts/fetch-host-tools.py` извлекает закреплённый static QEMU aarch64 из
официального Debian package. SHA256 пакета и executable зафиксированы в
`host-tools.lock`. Он находится только в `build/host-tools`, не устанавливается
в систему ПК или итоговый rootfs. Старый static QEMU7.2 на этом ПК не поддерживал
нужный glibc2.42/Python3.14 terminal ioctl; новый emulator прошёл реальный PTY probe.

Runner создаёт собственный binfmt_misc mount с обработчиком `F`. `/dev` и `/sys`
видны через временные bind mounts, `/proc`, `/run`, `/dev/shm` отдельные.
Private devpts и bind собственного ptmx позволяют Portage менять владельца PTY
на свой UID, не затрагивая терминалы ПК. Host `/dev/shm` и host binfmt не меняются.
`/opt/vermeer-build-rootfs-files` внутри chroot ссылается на каталог проекта.

Окружение chroot очищено от host HOME/PATH/LD_LIBRARY_PATH. `QEMU_CPU=cortex-a76`
задаёт базовый ARMv8 CPU без SVE. Итоговые compile flags берутся из make.conf,
а не из `-march=native` под эмулятором. Probe проверяет uname, GCC target, UID и
работу `pty.openpty`/termios. Реальная сборка Portage проверяет также отдельные UID.

Выход `exit` закрывает shell и снимает mounts только этого namespace. Не удаляйте
root-tree во время сборки. Перед внешней SDK-копией убедитесь, что вы вышли из
интерактивного chroot. `all` запускает этапы в отдельных namespaces и сохраняет
их журналы в `build/gentoo-image/logs/`.

QEMU проверяет userspace ABI и сборку. Он не эмулирует CAMSS/ADSP/GPU телефона
и не подтверждает работу драйверов на Vermeer.

Для source build Gentoo доступен [matching compiler backend на ПК](COMPILER_OFFLOAD.md).
Он выносит компиляцию C/C++ из QEMU, сохраняя целевую ARM64 среду и Portage sandbox.
