# Сборка U-Boot

```sh
./build-uboot.sh --config config.json
```

Нужны ARM64 GCC/binutils, make, flex/bison, Python, dtc и **настоящий** AOSP
mkbootimg v4. Скрипт использует `xiaomi_vermeer_defconfig` и существующий
`tools/vermeer/build.py` закреплённого порта. Проверки упаковщика сверяют ARM64
header, Android boot v4, размеры, выравнивание и контрольный DTB. AOSP mkbootimg
по умолчанию извлекается по pin sources.lock; `--mkbootimg PATH` позволяет явно
задать свой инструмент. В выделенном source export восстанавливается Git index
того же commit, чтобы manifest фиксировал реальную ревизию и source_dirty.

Результаты `output/.../u-boot/`: payload, DTB U-Boot, `boot_b.img`,
`vendor_boot_b.img` и манифест. Названия отражают текущую проверенную B-установку,
но builder сам не определяет слот и ничего не прошивает.
Комплект, проверенный на телефоне с `2027.01-rc4`, использует
`boot-embedded-dtb.img` в разделе `boot_b` и соответствующий `vendor_boot_b.img`.
В манифесте проверки указывается, какой вариант `boot` использовался.
Для будущей схемы нельзя просто переименовать слот без плана восстановления.
Для основной Gentoo после finalize выполните `./build-gentoo.sh uboot`.
Проверенные SHA256 прежнего output позволяют повторно использовать ту же сборку;
при несовпадении её надо сохранить отдельно. Старый output не стирается молча.

После обновления pin `u-boot` используйте отдельные `build_dir` и `output`
в конфигурации для `build-uboot.sh`. Старый source export и готовый пакет
защищены от замены другой ревизией. Пересобирать rootfs, ядро и пакеты Gentoo
ради обновления U-Boot не требуется.

DTB U-Boot управляет **U-Boot**. Полный Linux DTB передаётся отдельно при Linux
boot; не подменяйте его control DTB и не смешивайте DTBO Android с mainline DTS.
Для изменения меню отредактируйте board env в отдельной ветке источника,
соберите новый pin/lock и проверьте сначала временно. Работа USB host в этом
профиле не заявляется.
