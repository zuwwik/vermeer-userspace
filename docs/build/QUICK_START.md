# Быстрая сборка на ПК

Рабочий каталог — корень этого репозитория. Сначала подготовьте ARM64 SDK с
заголовками и библиотеками выбранной libc: [sysroot](SYSROOT.md). Компилятор
один не заменяет SDK с GLib, Qt, libva и остальными зависимостями.

```sh
cp config.example.json config.json
./configure.sh --libc glibc --cross-compile aarch64-unknown-linux-gnu- \
  --sysroot /opt/vermeer-sdk/glibc
./build.sh --list
./build.sh --plan
./build.sh --components haptics
```

Проверьте полученный ELF: `readelf -h -l output/glibc-systemd/rootfs/usr/local/bin/vermeer-haptics`.
Ожидается AArch64 и `ld-linux-aarch64.so.1`. Для musl — `ld-musl-aarch64.so.1`.
Компилятор с другим ABI останавливает сборку до создания пакета.

Для полной сборки задайте **новые** `build_dir` и `output` в config.json и выполните
`./build.sh --components all`. Зависимости между BSP-компонентами разрешаются
автоматически. Базовые библиотеки из SDK не скачиваются и не подменяются автоматически.
Подробный граф и нужные pkg-config модули выводит `--plan`.

```sh
python3 scripts/build-kernel.py --btrfs
python3 scripts/build-uboot.py --mkbootimg /opt/aosp/mkbootimg.py
./install.sh --bundle output/glibc-systemd --rootfs /mnt/gentoo --dry-run
```

В текущем config.example.json выбран systemd. Для OpenRC/runit требуется отдельная
интеграция жизненного цикла из [system](../system/OPENRC.md); успешная компиляция
не означает, что systemd unit автоматически стал OpenRC-службой.
