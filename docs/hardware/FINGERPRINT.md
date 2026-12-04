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
unlock и отказ незарегистрированного пальца проверялись. В Gentoo проверены enroll, match/no-match и unlock.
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
при проверке `--fuzz=0`. Для 6.7.6 в сборщике есть отдельный проверенный патч
`patches/kscreenlocker-6.7-start-authentication.patch`. Штатный
Gentoo пакет ставит отдельный `kde-fingerprint` PAM profile с pam_fprintd, парольный
profile остаётся штатным. Отображение FOD и unlock надо проверить после загрузки.
Исходник KWin6.7.6 содержит реализацию lockscreen-overlay-v1, которую использует
наш UI; проверено по архиву с SHA512 из подписанного Portage snapshot.

Отключение: остановить UI и `systemctl mask --runtime fprintd.service`.
Возврат `unmask --runtime`, затем обычный D-Bus вызов. Не убирайте общий QTEE
driver, если им пользуются другие TA. Файлы и D-Bus policy перечисляет manifest.

Для разрешения overlay в KWin нужен также установленный
`/usr/share/applications/org.vermeer.Fingerprint.desktop` с
`X-KDE-Wayland-Interfaces=kde_lockscreen_overlay_v1`; одного autostart-файла
недостаточно. Это исправление проверено на запущенной Gentoo.

Для длительного ожидания на локскрине сборщик задаёт `timeout=-1` только в
`/etc/pam.d/kde-fingerprint`. В fprintd 1.94.3 нужен также прилагаемый патч
`fprintd-1.94.3-infinite-timeout.patch`: без него вычитание из `ULONG_MAX`
превращает время ожидания в отрицательное число и проверка немедленно завершается.
Патч сохраняет конечные тайм-ауты и использует штатное бесконечное ожидание `poll`.
Лимит неверных попыток и парольный PAM-профиль не изменяются.

Драйвер ожидает касания до отмены проверки, сохраняя конечные тайм-ауты команд TA
и регистрации. UI сверяет активную проверку с fprintd вместо безусловного скрытия
через 130 секунд. Ожидание без пальца не включает HBM; после разблокировки,
отмены или завершения fprintd индикатор должен исчезать.

После системного сна KDE 6.7 возобновляет неинтерактивную проверку с учётом
задержки PAM. Парольный диалог остаётся ожидающим: его отмена в этой версии
засчитывалась Gentoo `pam_faillock` как неверный вход. Политика блокировки и
проверка введённого пароля не отключаются.

В fprintd 1.94.3 применяется `fprintd-1.94.3-suspend-release.patch`: libfprint
запрещает закрывать спящее устройство. Освобождение владельца теперь ждёт
возобновления, после чего сканер действительно закрывается. Иначе неудачное
закрытие оставляло открытый сканер без владельца, а следующий Claim завершался
ошибкой `already opened`. Повторный вход по отпечатку после сна проверен на
Gentoo, включая сон из меню KDE; перезапуск fprintd для восстановления не нужен.
