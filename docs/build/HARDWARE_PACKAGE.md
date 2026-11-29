# Состав, ABI и лицензии пакета

output/rootfs — только BSP добавки, не base OS/desktop/userdata. manifest.json
фиксирует файлы/режимы/хеши, компонентный состав и полные source pins;
components.json — владелец каждого staged файла, dependencies.json — ELF NEEDED.
packages/ содержит отдельные component tar.xz, общий BSP tar.xz, SHA256SUMS и
сгенерированный Gentoo overlay. Зависимости SDK не копируются целиком в пакет.

Напрямую переносятся совместимые firmware, текстовые UCM/udev/конфиги (после
проверки путей и версии), не native ELF. Native .so/daemons пересобираются для libc.
Kernel modules совпадают по kernelrelease/vermagic. Android .so — отдельный Bionic
ABI33, лежат в изолированном Waydroid payload, не в native linker path.

Source licenses сохраняются рядом с компонентами. Amplifier vendor data и
ACDB-derived voice blobs не получают новой свободной лицензии от этого проекта.
Поэтому amp firmware импортируется локально из своего проверенного файла;
voice blobs/controller исключены. Пример firmware/inputs.example.json:

```sh
python3 scripts/import-private.py --bundle output/glibc-systemd   --input private/firmware --manifest private/inputs.json
```

Manifest задаёт source/destination/SHA256 и только разрешённые firmware/profile/
calibration пути. Private stage не публикуется, старые public archives не меняются.
Не используйте import для biometric templates, shadow/passwd, ключей, machine-id.
Проверка hash не подтверждает происхождение или юридическое право распространения.
