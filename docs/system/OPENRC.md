# OpenRC: ручная адаптация, Not tested

Сборка native библиотек не зависит от systemd. Их готовые .service не исполняются
OpenRC. Для Alpine/OpenRC нужны отдельные init scripts и seat/session backend
(обычно elogind), а также D-Bus activation с корректными Exec путями.

Минимальный образец /etc/init.d/vermeer-rpc-rootpd:

```sh
#!/sbin/openrc-run
command=/usr/bin/hexagonrpcd
command_args="-f /dev/fastrpc-adsp -d adsp -R /usr/share/qcom/sm8550/Xiaomi/vermeer"
command_user=fastrpc:fastrpc
supervisor=supervise-daemon
depend() { need localmount; after udev; }
```

chmod0755, заранее создать fastrpc и runtime state. Firmware должен быть доступен
до открытия DSP. Sensorspd запускается вторым с -s. Пример не реализует BindsTo,
device disappearance/reappearance и readiness systemd варианта; эти события нужно
интегрировать с mdev/udev и supervisor перед объявлением Working.
rc-service NAME start/status/stop, rc-update add/del NAME default управляют запуском.

QTEE требует readonly bind calibration и защищённого writable state, а не только
переписанного ExecStart. Camera/audio запускаются в user session; Waydroid имеет
свой OpenRC lifecycle. Полный автоматический перенос этих гарантий в builder пока
не заявляется. Не ставьте systemd service hooks в OpenRC без адаптации.
