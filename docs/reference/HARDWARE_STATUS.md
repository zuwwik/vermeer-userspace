# Состояние аппаратуры на 29.11.2026

Working относится только к указанной проверке на текущей Nura, не к любой нагрузке.
Gentoo ещё не загружалась; везде **Not tested**.

| Функция | Nura | Gentoo | Патч / firmware | Доказательство / ограничение |
|---|---|---|---|---|
| [Wi-Fi](../hardware/WIFI.md) | Working | Not tested | board/firmware | SSH и передача данных по Wi-Fi |
| [Bluetooth](../hardware/BLUETOOTH.md) | Not tested | Not tested | QCA firmware | служба active; новый pairing/audio тест не выполнен |
| [Display/Touch](../hardware/DISPLAY.md) | Working | Not tested | board DRM/Goodix | реальная Plasma/input работа |
| [GPU/Vulkan](../hardware/GPU.md) | Partially working | Not tested | Mesa+GMU/ZAP | native графика и video pipeline; абсолютная стабильность не доказана |
| [Native Iris VAAPI](../hardware/VIDEO_CODECS.md) | Working | Not tested | kernel IRQ/drain + VAAPI | параллельные native decode/encode и Android 4K |
| [Android Iris](../hardware/WAYDROID.md) | Partially working | Not tested | API33 Codec2 | H264/VP9P0 decode, H264 encode; HEVC/AV1/10bit software |
| [Speakers/media](../hardware/AUDIO.md) | Working | Not tested | ADSP B + UCM/topology/AW | реальный звук в предыдущих проверках; не stock DSP protection |
| [Microphone](../hardware/MICROPHONES.md) | Partially working | Not tested | capture route/UCM | один AMIC1 в обоих stereo channels |
| [Vibration](../hardware/VIBRATION.md) | Not tested | Not tested | PM8550B/effects | на ПК glibc ARM64 ELF/QEMU; свежий физический тест не выполнен |
| [Fingerprint](../hardware/FINGERPRINT.md) | Working | Not tested | QTEE/Goodix TA/calibration/UI | enroll, persistent match, unlock и negative sample проверялись |
| [Cameras](../hardware/CAMERAS.md) | Partially working | Not tested | CAMSS/libcamera/SPA | 3 физических кадропотока, software ISP, serial access |
| [Torch](../hardware/FLASHLIGHT.md) | Not tested | Not tested | PMIC LED/uaccess | правила и LED path; свежий физический тест не выполнялся |
| [Sensors](../hardware/SENSORS.md) | Working | Not tested | FastRPC/libssc/proxy/profile | native orientation/light + 5 Android event streams |
| [Buttons](../hardware/BUTTONS.md) | Working | Not tested | PMIC/input/desktop | использование телефона и U-Boot menu |
| [USB gadget](../hardware/USB.md) | Working | Not tested | UDC/configfs | USB serial capture; U-Boot console/UMS ранее проверены |
| [USB host U-Boot](../hardware/USB.md) | Not supported | Not tested | отключён | после прежних synchronous abort |
| [USB host Linux](../hardware/USB.md) | Not tested | Not tested | role/VBUS | нужен отдельный реальный OTG тест |
| [UFS](../hardware/UFS.md) | Working | Not tested | board UFS/QMP | boot/read/write и filesystem I/O; не destructive stress |
| [Battery](../hardware/BATTERY.md) | Partially working | Not tested | PMIC GLINK/fuel gauge | индикация; точность/расход за ночь не измерены |
| [Charging](../hardware/CHARGING.md) | Not tested | Not tested | BQ/PMIC/type-C | мощность/долгая зарядка не проверялись |
| [Thermal](../hardware/THERMAL.md) | Not tested | Not tested | TSENS/LMH | нет доказанной полной температурной валидации |
| [Suspend/resume](../hardware/SUSPEND_RESUME.md) | Partially working | Not tested | PAM inhibit fix | 2 deep cycles success2/fail0; не ночная серия |
| [Cellular modem](../hardware/MODEM.md) | Disabled intentionally | Not tested | personal DTB only | EFS/NV повреждены; public DTS modem on |

Статусы: Working, Partially working, Not working, Not tested, Disabled intentionally,
Not supported. Отсутствие новых сообщений journal не заменяет functional test.
