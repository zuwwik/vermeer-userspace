# Gentoo Mobile с Phosh

Создайте **второй** чистый ARM64 stage3/rootfs. Этапы подписи, chroot, SDK,
аппаратной поддержки и первого запуска совпадают с
[Gentoo Desktop](GENTOO_DESKTOP.md), но библиотеки, Portage и `/etc` независимы.
Для общей поддержки сейчас проще одинаковая libc/systemd; другую libc собирайте
в отдельном SDK. Kernel/DTB/generic initramfs можно разделять независимо от libc.

Phosh/phoc не найдены в проверенном локальном основном дереве Gentoo. В этом
комплекте **нет выдуманного `emerge gui-wm/phosh`**. Перед установкой нужен
поддерживаемый arm64 ebuild из проверенного overlay либо собственный ebuild для
точных upstream версий и зависимостей. Исходники:
[Phosh](https://gitlab.gnome.org/World/Phosh/phosh),
[Phoc](https://gitlab.gnome.org/World/Phosh/phoc).
Проверяйте совместимость GTK/libadwaita/wlroots, экранной клавиатуры и logind.
Ветка Mobile сейчас **Not tested**, не готовый автоматически установленный DE.

Сначала добейтесь запуска Wayland compositor от обычного пользователя с seat/logind,
затем добавляйте Phosh и экранную клавиатуру в его штатную session file. Не запускайте
второй compositor поверх Plasma. Выберите один display manager и одну сессию.
KDE optical overlay для отпечатка не является Phosh lockscreen-плагином:
PAM/fprintd проверяйте отдельно, а FOD lockscreen UX здесь не подтверждён.

Используйте `root=PARTUUID=<mobile> rootfstype=btrfs rootflags=subvol=@ rootwait rw`,
свой fstab и конфигурацию [общего Home](../system/SHARED_HOME.md).
Не переносите KWin/Plasma пользовательские настройки в Phosh.
Отключение сотовых программ относится только к личному no-modem профилю;
FastRPC/SSC/ADSP/TEE остаются нужны для остальных устройств.
