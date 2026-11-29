# Службы и порядок запуска

Ниже реальные имена текущей Nura. В новом rootfs бинарные пути штатных служб
определяет пакет дистрибутива. Наш builder ставит обычные `/usr/bin`/`libexec`
версии sensors; Nura пока использует версионные `/usr/local/lib/vermeer-sensors/...`.

| Служба | Процесс / назначение | Зависимости и права | Запуск / отключение |
|---|---|---|---|
| msm-firmware-loader.service | /usr/sbin/msm-firmware-loader.sh, readonly firmware-разделы | root, sysfs firmware_class, до udev | ранняя firmware; не выключать вслепую |
| hexagonrpcd-adsp-rootpd.service | hexagonrpcd, ADSP root process domain | fastrpc, /dev/fastrpc-adsp, firmware/profile | udev device event; остановка нарушает SSC |
| hexagonrpcd-adsp-sensorspd.service | hexagonrpcd -s, SSC domain | rootpd, тот же DSP | udev; не включать дублирующий экземпляр |
| iio-sensor-proxy.service | iio-sensor-proxy, desktop orientation/light | D-Bus, libssc/FastRPC | D-Bus activation; stop временно отключает native sensors |
| vermeer-qtee-storage.service | /usr/local/libexec/vermeer-qtee-storage | root, /dev/tee0, private state, calibration readonly | требуется fprintd; StopWhenUnneeded |
| fprintd.service | штатный fprintd + native libfprint | D-Bus/polkit/TEE/Goodix/UI | D-Bus activation; stop прекращает аутентификацию |
| vermeer-camera-compat.service (user) | /usr/local/bin/vermeer-camera-compat | user PipeWire/WirePlumber, loopback42–44 | enable в graphical-session; disable убирает V4L2 bridges |
| vermeer-audio-hotplug.path (user) | наблюдение /dev/snd | user session | default.target; отключение возвращает риск stale ALSA handles |
| vermeer-audio-hotplug.service (user) | /usr/local/libexec/vermeer-audio-hotplug | только владельческая audio-сессия | вызывается path, не постоянный процесс |
| vermeer-adsp-dump@.service | /usr/local/libexec/vermeer-adsp-dump | root, только devcoredump выбранного события | udev, по требованию |
| vermeer-usb-serial.service | /usr/local/sbin/vermeer-usb-serial в эталоне | configfs/UDC, root | опциональный gadget; конфликтует с другим владельцем UDC |
| waydroid-container.service | Waydroid/LXC manager | root, binder/namespaces/netfilter, delegated cgroups | по необходимости; Android не нужен для native Linux |
| vermeer-waydroid-sensors.service | /usr/local/libexec/vermeer-waydroid-sensord | host SSC, hwbinder, Wayland socket пользователя | hook waydroid-sensord; PartOf container |
| NetworkManager.service | NetworkManager | root, Wi-Fi/firmware | enable; отключение рвёт SSH через Wi-Fi |
| bluetooth.service | bluetoothd | root, UART/QCA firmware | enable при использовании Bluetooth |
| pipewire.service, pipewire-pulse.service (user) | звуковой/медиа сервер | user runtime, D-Bus, ALSA | штатные user socket/units дистрибутива |
| wireplumber.service (user) | media policy | PipeWire и libcamera SPA plugin | штатная user session |
| sddm.service | display manager | DRM/input, PAM, logind | один display manager |

Для root-службы `NAME`:

```sh
systemctl status NAME
systemctl cat NAME
journalctl -b -u NAME --no-pager
systemctl stop NAME
systemctl start NAME
```

`stop` не отменяет D-Bus/udev activation. Чтобы временно запретить activation:
`systemctl mask --runtime NAME`; возврат `systemctl unmask --runtime NAME`.
Не делайте этого с firmware/FastRPC во время записи/вызова DSP.
`enable/disable` меняет autostart только для units с секцией Install.
Для user-служб те же команды с `--user`, выполняются владельцем сессии.
Не запускайте `systemctl --user` от root для управления аудио другого пользователя.

Builder не включает службы автоматически: личные firmware/calibration и доступ
пользователя сначала должны быть подготовлены. При переносе проверьте все пути
`systemctl cat`; версионный путь Nura не существует в чистой Gentoo.
