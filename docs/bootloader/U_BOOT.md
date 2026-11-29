# Порт U-Boot

Исходники vermeer-u-boot, точный pin sources.lock. Проверенный Linux-only профиль:
xiaomi_vermeer_defconfig, board/qualcomm/vermeer.env, tools/vermeer/build.py,
doc/board/qualcomm/vermeer.rst. Локальная исходная рабочая копия эталона была
/home/vomly/vermeer-uboot-linux-20261128/source-sync; сборочные скрипты нового
проекта не зависят от этого пути.

[Сборка](BUILD.md), [меню](BOOT_MENU.md), [UFS](UFS.md), [UMS](MASS_STORAGE.md),
[Fastboot](FASTBOOT.md), [восстановление](RECOVERY.md).
USB host остаётся выключенным, gadget используется. Не коммитьте экспериментальные
abort traces, сгенерированные образы и временные тесты в ветку порта.
