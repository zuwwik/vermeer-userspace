# Сон и пробуждение

## Устройство и зависимости

На Gentoo `/sys/power/mem_sleep` показывает `s2idle [deep]`. Повторные короткие
циклы из systemctl и KDE завершились без failed device; после исправлений KDE/PAM
и fprintd проверена разблокировка отпечатком после пробуждения. Wi-Fi и сенсоры
восстанавливаются. Длительный сон без USB и расход за ночь отдельно не измерены.

У Nura /etc/pam.d/sshd содержал pam_systemd.so inhibit=sleep. Каждый SSH блокировал сон. Удалён только inhibit=sleep, PAM registration/auth сохранены; новые сессии не держат sleep block.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
systemd-inhibit --list
cat /sys/power/mem_sleep
cat /sys/kernel/debug/suspend_stats
journalctl -k -b | grep -E "PM: suspend|suspend entry|suspend exit"
```

Проверяйте сон через KDE, wake power key, Wi-Fi/audio/sensors после resume и отключённого USB. Для автоматического пробуждения используйте RTC wake alarm, если RTC работает; сам alarm не доказывает длительность сна. Часы RTC могут отличаться от времени после NTP: относительный alarm сравнивается с RTC, а длительность сна — с CLOCK_BOOTTIME. Дождитесь изменения счётчиков suspend после асинхронного systemctl, прежде чем снимать alarm. Старые SSH-сеансы с запретом надо завершить.

## Отключение и возврат

Не копируйте PAM целиком между дистрибутивами. В Gentoo смотрите фактический systemd-inhibit; опция inhibit= зависит от версии pam_systemd. Откат одной опции восстановит запрет, а не «починит» сон.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
