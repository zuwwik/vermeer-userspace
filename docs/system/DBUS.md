# D-Bus и polkit

Системная шина: NetworkManager, BlueZ, fprintd, iio-sensor-proxy, policy. User bus:
PipeWire/WirePlumber, KDE, illumination UI. Адреса разных шин не взаимозаменяемы.
Builder ставит только специфичную Goodix illumination policy из исходников,
не копирует весь /etc/dbus-1 и не разрешает все методы всем пользователям.

```sh
busctl --system list
busctl --user list
journalctl -b -u dbus --no-pager
```

Для разрешений проверяйте активную logind session и штатные polkit actions.
Не добавляйте blanket polkit YES для всех fprintd действий ради теста.
Ошибка root monitor-sensor из неподходящей сессии не доказывает отсутствие SSC.
При переносе сохраните D-Bus service Exec paths, group и unit имена; не запускайте
D-Bus daemon внутри каждого hardware helper.
