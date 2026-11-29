# Пакеты Gentoo по компонентам

После успешной сборки builder создаёт `output/<variant>/packages/gentoo-overlay`
и `gentoo-distfiles`. Для каждого выбранного компонента создаётся ebuild; метапакет
`sys-apps/vermeer-bsp` зависит от точных версий всех компонентов этой сборки.
libcamera и libfprint используют свои реальные category/package/SLOT, поэтому
Portage учитывает библиотечные замены и зависимости fprintd. Iio-sensor-proxy,
libssc/hexagonrpc и helper packages предоставляет этот локальный overlay.
Это локальная упаковка проверенных cross-бинарников, не готовый официальный overlay.

```sh
sudo mkdir -p /var/db/repos/vermeer
sudo cp -a output/glibc-systemd/packages/gentoo-overlay/. /var/db/repos/vermeer/
```

В target Gentoo `/etc/portage/repos.conf/vermeer.conf`:

```ini
[vermeer]
location = /var/db/repos/vermeer
masters = gentoo
auto-sync = no
```

Скопируйте содержимое `gentoo-distfiles` в DISTDIR целевой системы
(`portageq envvar DISTDIR`). Убедитесь, что libc/вариант соответствует target,
сравните SHA256 исходных component archives со своим `packages/SHA256SUMS`.
Затем в ARM64 chroot, для **каждого** ebuild с SRC_URI, создайте Manifest:

```sh
find /var/db/repos/vermeer -name '*.ebuild' -exec ebuild {} manifest \;
emerge -pv sys-apps/vermeer-bsp
emerge --ask sys-apps/vermeer-bsp
```

Обновляйте существующий overlay только после проверки изменений. Не объединяйте
два разных glibc/musl набора в одном DISTDIR/overlay без разделения имён.
Ebuild проверяет manifest, хеши, архитектурный target и libc; службы автоматически
не запускает. Не отключайте collision-protect. Если появляется collision со
штатным провайдером, сначала разберите владельцев/слоты и Portage план.

Профиль сборки минимален: эти ebuild не обещают все USE-возможности upstream
Gentoo пакетов (например Python/GStreamer libcamera или другие сканеры отпечатков).
Если приложение требует эти USE/ABI, пересоберите соответствующий source ebuild
из своего fork, а не подделывайте USE-флаг на бинарнике. Версии forks и патчи
сохраняются в sources.lock и доступны для такой сборки.

Удаление: `emerge --ask --depclean sys-apps/vermeer-bsp`, затем оценка depclean
осиротевших компонентов. Биометрические данные и личные firmware не принадлежат
этим публичным пакетам. Полная установка этого overlay на Gentoo ARM64 ещё
**Not tested**; на ПК проверена генерация и синтаксис ebuild для haptics.
