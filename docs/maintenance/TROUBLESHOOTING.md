# Диагностика по симптомам

Сначала фиксируйте boot ID, uname -a, время/monotonic и конкретный сценарий.
После hard reset: journalctl -b -1 -k, journalctl --list-boots, /sys/fs/pstore.
Пустой pstore не доказывает штатное выключение. Сохраняйте вывод на ПК до изменения.

| Симптом | Проверка и следующий шаг |
|---|---|
| Нет root mount | cmdline root/PARTUUID/subvol, initramfs lsinitrd, kernel UFS/Btrfs |
| TTY → чёрный экран | sddm/session журнал, EGL renderer, permissions DRM, session profile |
| Нет touch | Goodix SPI/input events/libinput; не путать optical fingerprint |
| Нет звука/микрофона | ADSP state, ALSA card/UCM, wpctl routing, stereo capture frontend |
| Нет Wi-Fi/BT | firmware filename, rfkill, PCIe/UART, NetworkManager/BlueZ logs |
| Нет vibration | input name/uaccess, effect file, user session |
| FP Out of memory | CMA и TEE allocations; далее TA/private calibration/UI |
| Камера видна, кадров нет | CAMSS busy, SPA ABI, loopback client events, native capture |
| 4K дёргается | фактический codec/resolution/decoder, dropped frames, thermal; не считать auto1440p успехом |
| Нет USB | role/UDC/VBUS, один configfs owner; U-Boot host пока unsupported |
| Не спит | inhibitors, KDE/logind policy, suspend_stats и PM logs |
| Долго shutdown | journal stopping units, ALSA stale handles, reboot без USB отдельным тестом |
| Большой расход | активные clients/thermal/runtime PM; одинаковые измеримые условия |
| Ошибки ФС | сначала offline backup; не blind btrfs check --repair/mkfs |

Подробные команды и обратимые отключения — на соответствующих аппаратных страницах.
При полном hang сначала собирайте serial/pstore, не объясняйте его автоматически
нормальным sleep. Android init DM_DEV_STATUS/sysctl-readonly предупреждения в
Waydroid надо отличать от kernel panic; не делайте proc/sys writable ради тишины.
Ни один тест не подтверждает «никогда не зависнет».
