# Микрофоны

## Устройство и зависимости

Capture path использует те же ADSP/ALSA UCM, что и AUDIO. Отдельный звук с модема не нужен для обычной записи.

Компонент audio, корректный UCM capture profile, разрешение desktop/portal приложения. Не подменяйте media UCM voice-only профилем.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
arecord -l
wpctl status
arecord -d 5 -f S16_LE -r 48000 -c 2 /tmp/vermeer-mic.wav
```

UCM CapturePCM использует stereo-only frontend с одним физическим AMIC1 в обоих каналах; это не два независимых микрофона. Запись является активной проверкой: выполняйте по собственному запросу, прослушайте её и удалите файл. Проверяйте выбранный default source, mute, уровень, затем UCM/ALSA ошибки. Не публикуйте записанный голос.

## Отключение и возврат

Отключите источник через wpctl set-mute ID 1; возврат 0. Остановка WirePlumber влияет также на динамики и камеры.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
