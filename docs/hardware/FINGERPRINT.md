# Goodix optical fingerprint: native Linux

Цепочка: kernel `CONFIG_GOODIX_FINGERPRINT=m`, `CONFIG_QCOMTEE=m` →
`/dev/goodix_fp` и `/dev/tee0` → native vermeer-fingerprint backend →
libfprint `goodixvermeer` → fprintd/PAM → illumination UI.
Android HAL/libhybris для этого пути не нужны. Закрытая исходная подписанная
TA Goodix `gfvermeer` исполняется внутри TEE; алгоритм не заменён открытым.

```sh
./build.sh --components fingerprint
./build.sh --components fingerprint-ui
```

Нужны актуальные экспортированные kernel UAPI (QTEE/Goodix), QCBOR/libqcomtee,
GLib/GUsb/GUdev, fprintd и Qt6 Gui/Qml/Quick/DBus/Wayland для desktop UI.
Qt host tools должны совпадать с target Qt. Версии всех forks в sources.lock.
Публичные исходники: vermeer-fingerprint, vermeer-libfprint,
vermeer-qtee-supplicant. Точные build commands реализованы в recipes.py.

TA: `/usr/lib/firmware/goodix/gfvermeer.elf`; значение можно задать
`LIBFPRINT_VERMEER_FIRMWARE`. Личная **readonly** калибровка:
`/usr/local/share/vermeer-fingerprint/calibration`. Writable Linux state:
`/var/lib/vermeer-fingerprint`, root:root 0700, UMask0077.
`vermeer-qtee-storage.service` bind-монтирует calibration readonly внутрь
ожидаемого TA пространства, не открывает Android persist для записи.
Нельзя подменять factory matrices данными другого телефона или регенерировать
их в оригинальном persist. Шаблоны отпечатков не переносятся в пакет/Git.

Испытанная TA из A: V03.02.07.83 / algorithm3.02.00.03. Это отдельный выбор от
ADSP firmware B; выражение «всё брать из одного слота» здесь неправильно.
TA около15MiB, нужен запас CMA. В стабильном config CMA256MiB; прежний CMA32MiB
исчерпывался. `Open failed ... Out of memory` не лечится PAM-патчем.

Включение — D-Bus activation fprintd и его Requires на QTEE storage. Запускайте
проверку от обычного пользователя в графической сессии:

```sh
systemctl status fprintd vermeer-qtee-storage
journalctl -b -u fprintd -u vermeer-qtee-storage --no-pager
fprintd-list "$USER"
fprintd-verify
```

Регистрацию `fprintd-enroll` выполняйте только по явному собственному действию;
обычная диагностика её не запускает. На Nura enrollment, сохранение после reboot,
unlock и отказ незарегистрированного пальца проверялись. В Gentoo — Not tested.
Оставьте пароль и проверьте PAM по штатным Gentoo правилам; не заменяйте login/PAM
целиком примером из другого дистрибутива.

FOD на KDE зависит от lockscreen overlay protocol и readiness workers.
В vermeer-fingerprint есть версия патча KScreenLocker6.8.3; перед применением
сверьте source version, это не универсальный бинарный патч. UI не вызывает
SimulateUserActivity при начале authentication, чтобы не будить только что
погашенный экран. HBM включается при реальном контакте/presentation и выключается
по завершении. Phosh lockscreen integration этим патчем не реализуется.

В проверенном Portage стабильная KScreenLocker6.7.6 использует PAM worker в
QThread, а 6.8.3 — другой readiness API. Patch6.8.3 на исходник6.7.6 не применяется
при проверке `--fuzz=0`; в новую Gentoo он автоматически не переносится. Штатный
Gentoo пакет ставит отдельный `kde-fingerprint` PAM profile с pam_fprintd, парольный
profile остаётся штатным. Отображение FOD и unlock надо проверить после загрузки.
Исходник KWin6.7.6 содержит реализацию lockscreen-overlay-v1, которую использует
наш UI; проверено по архиву с SHA512 из подписанного Portage snapshot.

Отключение: остановить UI и `systemctl mask --runtime fprintd.service`.
Возврат `unmask --runtime`, затем обычный D-Bus вызов. Не убирайте общий QTEE
driver, если им пользуются другие TA. Файлы и D-Bus policy перечисляет manifest.
