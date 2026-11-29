# Systemd профиль

Это init-система эталонной Nura и основной Gentoo цели. Имена и порядок служб —
[SERVICE_LIST](../reference/SERVICE_LIST.md). После offline установки в target:

```sh
systemd-sysusers
systemd-tmpfiles --create
systemctl daemon-reload
udevadm control --reload-rules
```

Выполняйте в загруженной целевой ОС; для offline enable используйте systemctl
--root=/mnt/gentoo enable NAME, без --now. User units включаются владельцем
графической сессии, не root. Не запускайте несколько audio servers/compositors.
D-Bus, udev и socket activation не равны обычному enable.

Сон: systemd-inhibit --list показывает реальных blockers. Не переносите Nura PAM
stack в Gentoo. Исходный prohibit inhibit=sleep был только Nura настройкой SSH,
не обязательной частью pam_systemd. Правильный откат хранится в файлобэкапе.
