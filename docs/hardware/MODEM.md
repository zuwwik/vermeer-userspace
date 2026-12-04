# Личный no-modem профиль

## Устройство и зависимости

На этом аппарате после очистки EFS отсутствуют рабочие NV/IMEI, сотовая связь не используется. Публичный kernel DTS **оставляет remoteproc_mpss включённым** для остальных пользователей.

Для личного DTB: `./build-kernel.sh --disable-modem`. Меняются только MPSS
`/soc@0/remoteproc@4080000` и cellular IPA `/soc@0/ipa@3f40000`, как в работающем
личном DTB #16. Обе ноды остаются включены в публичном исходном DTS.
Call-audio/ofono/calls/SMS сборщик не добавляет. Gentoo plasma-nm зависит от
ModemManager, поэтому его пакет может присутствовать как зависимость KDE.
Личный `disable_modem=true` маскирует **службу** ModemManager, чтобы D-Bus её не
запускал. Для остальных общий config=false этого не делает.

Версии исходников: [sources.lock](../../sources.lock), сборочные зависимости —
[DEPENDENCIES](../build/DEPENDENCIES.md), фактические файлы —
[FILE_MANIFEST](../reference/FILE_MANIFEST.md). Конфигурация ядра:
[vermeer-stable.config](../../configs/kernel/vermeer-stable.config).

## Проверка и диагностика

```sh
systemctl list-unit-files | grep -Ei "modem|ofono|calls"
cat /sys/class/remoteproc/*/name
cat /sys/class/remoteproc/*/state
```

Не стирайте modem_b: там и другие firmware. Нельзя отключать ADSP/CDSP, PMIC GLINK, QRTR, FastRPC, TEE только из-за имени Qualcomm/modem. No-modem не восстанавливает EFS и не создаёт IMEI.

## Отключение и возврат

Сначала disable/mask только modem-specific user services; возврат unmask/install. Возврат MPSS — обычный публичный DTB без --disable-modem, но на повреждённом EFS это не гарантирует рабочую сеть.

Для удаления файлов BSP используйте пакетный менеджер либо
[проверяемый откат](../build/INSTALLATION.md). Не переносите musl ELF в glibc.
Проверки Nura и Gentoo с указанием ограничений собраны в
[таблице поддержки](../reference/HARDWARE_STATUS.md).
