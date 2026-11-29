# Карта аппаратуры

| Подсистема | Путь поддержки |
|---|---|
| Adreno A740/display | DRM MSM/DPU/DSI/GMU + Mesa Freedreno/Turnip |
| UFS | ufshcd-qcom + QMP PHY, built-in для раннего root |
| Touch | Goodix Berlin SPI; отдельно optical Goodix fingerprint |
| Fingerprint | Linux Goodix resource driver + QTEE + signed TA + native libfprint |
| Audio | ADSP/AudioReach, WCD/SoundWire, AW88261, UCM/topology |
| Sensors | ADSP FastRPC/SSC + hexagonrpc/libssc/iio-sensor-proxy |
| Cameras | CAMSS, OV16A1Q/OVX8000/IMX355 + software ISP libcamera |
| Video | Iris V4L2 + qcom VAAPI; отдельный Android Codec2 HAL |
| Power | PMIC/GLINK/fuel gauge/thermal, независимы от сотового UI |

[DTS и конфиг](../kernel/DEVICE_TREE.md) — источник имён узлов/частот.
Не переносите питание/OPP от sheng или sm7150 по похожему названию.
Для каждой строки есть отдельная [аппаратная страница](../hardware/README.md)
с зависимостями, путями, проверками и отключением.
