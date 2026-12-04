# Кнопки

## Устройство и зависимости

PMIC power/resin/GPIO keys, input subsystem; U-Boot имеет отдельный button driver.

Linux logind + PowerDevil, один владелец действий power/suspend; screen blank не равен screen lock.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
cat /proc/bus/input/devices
loginctl session-status
systemd-inhibit --list
```

Проверьте физические события evtest для правильного input node и logind/KDE actions. Не переназначайте одну кнопку одновременно в logind и PowerDevil. Переход в сон мог блокироваться SSH PAM inhibit=sleep — причина уже исправлена в эталоне.

## Отключение и возврат

Меняйте desktop power policy с сохранением старого файла. Не отключайте PMIC key driver, иначе теряется обычный путь управления.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
