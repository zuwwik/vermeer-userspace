# UFS в U-Boot и Linux

Не путайте Linux `/dev/sda` с номером LUN `scsi 0`. U-Boot видит несколько LUN;
GPT с пользовательскими разделами находится на проверенном LUN 0. Остальные
boot/vendor LUN нельзя выбирать по размеру или чужому логу.

```text
ufs init 0
scsi scan
scsi info
part list scsi 0
part number scsi 0 esp vermeer_esp
part uuid scsi 0:${vermeer_esp} esp_uuid
```

Эти команды читают информацию. `part uuid` выводит PARTUUID GPT-раздела, это не UUID
ФС. Номер раздела в `/dev/sda31` может измениться после переразметки; для новой схемы
используйте свои проверенные labels/UUID и сохраняйте таблицу до изменения.

Проверенный U-Boot ограничен HS-G1 Rate B, одной lane и запросами 64 KiB.
Это осознанный консервативный режим после прежних controller/OCS ошибок, не
максимальная скорость UFS SM8550. Не переносите частоты/gear от sheng без сверки
PHY, питания и reference clock. После передачи управления Linux настраивает
свой UFS драйвер и PM; состояние U-Boot не означает постоянную смену прошивки UFS.

`CONFIG_UFS_PROTECT_CONFIG` запрещает опасные persistent configuration-записи.
Обычные чтение/запись блоков для UMS доступны; весь накопитель не RO.
Не используйте UFS provisioning, config descriptor writes, GPT write или erase
для диагностики OCS. Спам OCS указывает ошибку I/O, но не доказывает, что именно
U-Boot стёр GPT: предыдущий EDL-инцидент не имеет достаточного сохранённого стека.

В Linux: `lsblk -o NAME,SIZE,FSTYPE,PARTLABEL,PARTUUID,MOUNTPOINTS`,
`journalctl -k -b | grep -Ei 'ufs|scsi|I/O error'`. Прежде чем исправлять ФС,
снимите образ/бэкап; `fsck` не восстанавливает питание/PHY и может изменить данные.
