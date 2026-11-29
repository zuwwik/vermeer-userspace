# Zram

Для systemd можно использовать штатный sys-apps/zram-generator. Начните с умеренного
размера, не равного всей RAM вслепую; zstd экономит память ценой CPU.
Пример /etc/systemd/zram-generator.conf:

```ini
[zram0]
zram-size = min(ram / 2, 4096)
compression-algorithm = zstd
```

После штатного применения проверьте zramctl, swapon --show, memory pressure и
нагрузку CPU. Zram не лечит deadlock/IRQ MMIO и не доказывает исправление Iris.
Для отката удалите только свой конфиг и штатно выключите swap при достаточной
свободной RAM. Не выполняйте swapoff на загруженной системе без оценки памяти.
