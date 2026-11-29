# Firmware: происхождение, слот и приватные входные данные

Firmware не определяется libc: подписанный DSP/GPU/BT образ можно переносить при
совместимости с **этой** платой и драйвером. Это не разрешение переносить заводские
калибровки другого телефона или распространять любые vendor blobs.

DTS стабильного Vermeer запрашивает ADSP `adsp.mbn`, CDSP `cdsp.mbn`, MPSS `modem.mbn`,
GPU `qcom/sm8550/a740_zap.mbn`, Iris `qcom/vpu/vpu30_4v.mbn`, усилитель
`qcom/sm8550/aw882xx_acf.bin`. Полный список смотрите в закреплённом DTS и журнале
`Direct firmware load`. Wi-Fi/BT дополнительно запрашивают файлы из своих драйверов.
Не заменяйте отсутствие одного файла удалением всего узла DSP.

В эталоне ранний `msm-firmware-loader.service` readonly монтирует vendor firmware
разделы и создаёт runtime lookup-tree. Скрипт эталона явно выбирает `_b`.
Личный проверенный ADSP дополнительно выбран из
`/usr/local/lib/vermeer-sensors/20261121-verified-slot-b/firmware` через
`vermeer-adsp-firmware`. Это **не универсальный выбор слота для всех аппаратов**.

Для чистой Gentoo доступны два подхода:

1. Подготовить обычное `/lib/firmware` из законно полученных подходящих файлов,
   сохраняя точные пути DTS, и включить необходимые ранние файлы в initramfs.
2. Осознанно перенести readonly firmware-loader с явно выбранными разделами
   конкретного аппарата; сохранить запуск до modprobe/udev-запросов. Скрипт Nura
   хранится в `vermeer-userspace/rootfs`, но builder не запускает его и не
   устанавливает молча его жёсткий выбор B.

ADSP firmware и FastRPC DSP `.so`/SSC registry profile — связанный набор. Для
сенсоров нужны `/usr/share/qcom/sm8550/Xiaomi/vermeer/{dsp/adsp,sensors,socinfo}`,
приватная копия правильного registry и отдельный writable Linux state.
Прошивка DSP исполняет свои Hexagon `.so`; они не являются ARM64/glibc библиотеками.
Не кладите их в `/usr/lib64` native linker path.

Создавайте локальный манифест SHA256 с относительными путями, происхождением,
версией/слотом и лицензией. Храните в `private/` (Git ignored). Права приватных
исходных данных — root:root, 0700 каталоги/0600 файлы; runtime DSP доступ даётся
только fastrpc согласно профилю. Goodix calibration остаётся readonly, шаблоны
Linux живут отдельно. См. [отпечаток](../hardware/FINGERPRINT.md).

`modem_b` содержит firmware и для общих подсистем: отключение MPSS не разрешает
удалять/стирать этот раздел. Ни loader, ни сборщик не должны писать в EFS,
persist, GPT или UFS configuration descriptors. Перед переносом — отдельный
бэкап, сверка хешей и [лицензий](../build/HARDWARE_PACKAGE.md).
