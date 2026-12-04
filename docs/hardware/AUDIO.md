# Звук и усилители

## Устройство и зависимости

SM8550 AudioReach/Q6/ADSP, WCD/SoundWire, AW88261 TDM. DTS firmware-name усилителя qcom/sm8550/aw882xx_acf.bin. Медиа зависят от ADSP даже при выключенном MPSS.

./build.sh --components audio,controls. vermeer-audio даёт ucm2 и firmware/qcom/sm8550/*.bin; обычные ALSA/PipeWire/WirePlumber берутся из дистрибутива. Voice controller и vermeer-call-audio.service в BSP не устанавливаются.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
aplay -l
cat /proc/asound/cards
wpctl status
systemctl --user status pipewire wireplumber
journalctl -k -b | grep -Ei "adsp|audio|aw882|soundwire"
```

Проверяйте реальное воспроизведение с умеренной громкостью, routing и звук после suspend. Если ALSA card исчезла, сначала ADSP/firmware, затем hotplug helper; не держите старый PCM из бесконечного restart loop.

## Отключение и возврат

systemctl --user stop pipewire-pulse wireplumber pipewire останавливает медиа. Возврат штатными user units/socket activation. Не выгружайте ADSP, когда активны сенсоры/аудио.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
