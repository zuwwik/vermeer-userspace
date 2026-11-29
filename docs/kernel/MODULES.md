# Совпадающие модули

Результат build-kernel: kernel-*/rootfs/lib/modules/<kernelrelease>. Скопируйте
дерево в каждую целевую систему, затем выполните `depmod <kernelrelease>` в ней.
Не заменяйте только Image.gz и не оставляйте старые modules.dep.

```sh
uname -r
modinfo qcom_iris | grep -E 'filename|vermagic'
lsmod
```

Для camera bridge добавьте --camera-loopback к build-kernel: pinned
v4l2loopback0.15.4 собирается через Kbuild того же out/config.
Udev/modprobe config создаёт video42/43/44. Эти номера задаются bridge profile,
а decoder/encoder номера надо отдельно сверять.
Не удаляйте модуль с активными FD и не подменяйте загруженную библиотеку.
После установки на offline rootfs: sync, затем нормальный reboot; live rmmod
допустим только при уверенно остановленных клиентах и не нужен для обычного обновления.
