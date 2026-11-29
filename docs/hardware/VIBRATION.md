# Вибрация

## Устройство и зависимости

PM8550B input force-feedback, имя устройства qcom-pm8550b-haptics. Udev создаёт /dev/input/vermeer-haptics и uaccess для активного пользователя.

./build.sh --components haptics. Устанавливаются /usr/local/bin/vermeer-haptics, /etc/udev/rules.d/72-vermeer-haptics.rules, /usr/local/share/vermeer-haptics/vibrator effects (фактический список в manifest). libc-зависим только ELF.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
vermeer-haptics --list
vermeer-haptics --dry-run rumble 80 30
vermeer-haptics rumble 80 30
```

Последняя команда физически запускает вибрацию. На ПК проверены glibc ARM64 сборка и --help через QEMU; аппаратный тест нового Gentoo пакета ещё не сделан. Ошибка доступа: login session/uaccess, имя input, драйвер; не chmod 777 всем event*.

## Отключение и возврат

Не выбирайте haptics при сборке, если функция не нужна. Удалите только его пакет/udev rule, не весь input subsystem. Возврат — установка/udev reload.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Состояние Nura и ещё не проверенной Gentoo разделено в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
