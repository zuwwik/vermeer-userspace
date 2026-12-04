# Управление питанием

## Устройство и зависимости

Runtime PM не то же самое, что system suspend. При простое Iris должен уходить в runtime suspend; постоянные открытые decoder/camera streams мешают экономии.

PowerDevil/logind/UPower и корректные firmware/driver callbacks. В публичный BSP не добавлено непроверенное USB PM правило.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
systemd-inhibit --list
loginctl list-sessions
systemctl --user status vermeer-audio-hotplug.path
```

После удаления ALSA device hotplug helper освобождает старые пользовательские audio handles. Для долгого shutdown проверяйте journal -b -1 и stopping units, а не только последнюю картинку plymouthd. Ребут без USB проверяется отдельно.

## Отключение и возврат

Не отключайте общие Qualcomm подсистемы ради отсутствующего модема. Сначала optional services/клиенты, затем измерение расхода. Возврат — штатные policies и согласованный kernel set.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
