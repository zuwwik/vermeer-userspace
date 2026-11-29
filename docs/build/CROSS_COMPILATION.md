# Cross-сборка: glibc и musl

На Gentoo x86_64 установите `sys-devel/crossdev`; актуальный механизм описан
в [официальном crossdev](https://github.com/gentoo/crossdev). Настройте отдельный
локальный overlay для crossdev по его README. Типичные целевые tuple:

```sh
sudo crossdev --target aarch64-unknown-linux-gnu
sudo crossdev --target aarch64-unknown-linux-musl
```

Проверьте доступные опции своей версии через `crossdev --help`; эти команды создают
toolchain, но не GLib/Qt SDK. Для уже имеющегося `aarch64-linux-gnu-gcc` можно указать
`cross_compile: "aarch64-linux-gnu-"`: builder проверит фактический ELF.

Выбор `libc` меняет проверку ABI, каталоги сборки и пакет. Подмена строки `musl`
без соответствующего компилятора/sysroot не поддерживается. Android HAL собираются
NDK под Bionic независимо от libc Linux-хоста.

Meson: файл `build/.../meson.ini`; CMake: `toolchain.cmake`. Для Autotools задавайте
`--build=$(gcc -dumpmachine) --host=aarch64-unknown-linux-gnu --prefix=/usr`,
`CC=<tuple>-gcc --sysroot=...`, `DESTDIR=<stage>`; результаты configure cache
не переносите между libc. Для Rust используйте соответствующий rustup target,
целевой linker и отдельный `CARGO_TARGET_DIR`; C-зависимости crate тоже целевые.
Builder не вызывает Cargo, пока среди компонентов нет Rust-кода.

Qt требует **host** moc/qmlcachegen/wayland-scanner той же версии, что и target Qt.
При необходимости добавьте `qt_host_path` в config.json. Ошибку несовпадения Qt
не обходите запуском ARM64 moc на x86_64 без осознанной QEMU-настройки.
