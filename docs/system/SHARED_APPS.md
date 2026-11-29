# Общие приложения

Общий `/usr` между двумя Gentoo не допускается: разные Portage DB, ABI и версии
библиотек. Общий раздел предназначен для данных и независимого Flatpak installation.

В обеих системах `/etc/flatpak/installations.d/shared.conf`:

```ini
[Installation "shared"]
Path=/shared/apps/flatpak
DisplayName=Shared applications
StorageType=harddisk
```

После штатной установки Flatpak и монтирования раздела:
`flatpak --installation=shared list`. Репозитории добавляйте явной командой
для этой installation, приложение устанавливайте один раз. Права записи
предоставляет штатная polkit политика Flatpak, не chmod 777.
Разные ОС не должны одновременно менять один repo из разных namespaces.
Native локальные приложения устанавливаются отдельно в соответствующий rootfs.
