# Runit: адаптация, Not tested

В Void runit сервис определяется /etc/sv/NAME/run и supervisor symlink в /var/service.
Пример запуска rootpd (после настройки user/firmware/profile):

```sh
#!/bin/sh
exec 2>&1
exec chpst -u fastrpc:fastrpc /usr/bin/hexagonrpcd \
  -f /dev/fastrpc-adsp -d adsp -R /usr/share/qcom/sm8550/Xiaomi/vermeer
```

Сначала rootpd, затем sensorspd с -s; не добавляйте второй daemon поверх штатного.
Для stop/start/status используются sv down/up/status NAME. В runit нет прямой
замены BindsTo/ConditionPathExists/Type=notify. Device recovery, readiness и
завершение дочерних клиентов требуют отдельного аккуратного supervision сценария.

Логирование через svlogd, state/perms через install/user management Void.
QTEE readonly calibration mount и user audio/Wayland lifecycle сохраняются.
Пока эти части не проверены на аппарате, статус runit — Not tested, а не Working.
