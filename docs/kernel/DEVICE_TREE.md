# Device Tree

Основной файл: arch/arm64/boot/dts/qcom/sm8550-xiaomi-vermeer.dts в kernel pin.
Наследует SM8550 и PMIC описания. Питание, IRQ, GPIO/reset, clocks/OPP, IOMMU,
reserved-memory, regulator и pinctrl надо рассматривать вместе.

```sh
dtc -I dtb -O dts sm8550-xiaomi-vermeer.dtb > resolved.dts
fdtget -t s sm8550-xiaomi-vermeer.dtb / compatible
fdtget -t s sm8550-xiaomi-vermeer.dtb /soc@0/remoteproc@4080000 status
```

Последний узел — MPSS в закреплённом DTS. --disable-modem использует fdtput только
на выходной копии; ADSP/CDSP/PMIC GLINK остаются. Сверяйте полное дерево при
обновлении pin, не применяйте путь к неизвестному DTB. Для сравнения clocks/питания
с Android декомпилируйте stock DTB/DTBO и учитывайте overlay applicability;
одинаковый SoC не гарантирует одинаковую плату/регуляторы.
Предупреждения dtc от декомпиляции нельзя автоматически считать новой runtime ошибкой.
