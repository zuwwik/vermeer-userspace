# Конфигурация ядра

Эталон сохранён в configs/kernel/vermeer-stable.config, без встроенного rootfs
или личных ключей. UFS/QMP, DRM/display и root path не следует внезапно превращать
в modules без initramfs. CMA256MiB нужен проверенному TEE/FOD allocation path.
В эталоне BTRFS_FS **не включён**; отдельный --btrfs профиль исправляет это.

Waydroid требует binder/binderfs, namespaces, cgroups, IPv4/IPv6 multiple tables,
FIB rules, netfilter mark/owner и firewall/NAT. Наличие binder node не проверяет
сетевые policy rules. Экспортированный полный config позволяет проверить реальные
опции без списка вымышленных Kconfig.

После изменений: olddefconfig, diffconfig, проверка Image/module release и отдельный
загрузочный тест с путём отката. Не удаляйте все Qualcomm опции ради no-modem.
Функции с `=y` не выгружаются rmmod; `=m` можно выгружать только без клиентов.
