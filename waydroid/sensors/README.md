# Vermeer SSC sensors in Waydroid

Host-side Android Sensors HIDL 1.0 service using the installed libssc and
libgbinder. `service.cpp`, `hybrisbindertypes.h`, and `LICENSE` originate from
<https://github.com/waydroid/waydroid-sensors>; the transport's empty-vector access
is corrected here. `Sensors.cpp` replaces its sensorfw backend with native SSC.

The five handles expose real accelerometer, gyroscope, magnetometer, light,
and proximity measurements. Android builds its software fusion sensors from
these inputs. Timestamps use the shared kernel's CLOCK_BOOTTIME, vectors use
SI units, and queue storage is bounded. Sampling requests throttle delivery;
libssc controls the underlying firmware sampling rate. These are non-wakeup
sensors, including proximity: clients can request it with
`getDefaultSensor(type, false)`. Suspend/wakeup sensor delivery is not claimed.

Waydroid's display dimensions change with KDE output rotation. The bridge follows
the first Wayland output and transforms all three vector sensors into that
display's reference frame. Passing native portrait axes unchanged results in
an additional Android rotation when KDE has already turned the display.
This deployment targets the phone's single built-in output. The default socket
is `/run/user/10000/wayland-1`; override `VERMEER_WAYLAND_SOCKET` for another session.

SSC channels are rediscovered after `/dev/fastrpc-adsp` is replaced, preserving
active subscriptions. This recovers sensor delivery after ADSP restarts; it does
not fix the spontaneous ADSP firmware exception itself.

Build on aarch64/musl with a C++17 compiler and the `glib`, `libgbinder`,
`libglibutil`, `libssc`, and `wayland-client` development packages:

```sh
sh build.sh
./vermeer-waydroid-sensord --probe
```

Stop the Waydroid session and container before installing. Preserve backups of
the binaries, unit, configuration and properties. Install the binary as
`/usr/local/libexec/vermeer-waydroid-sensord`, the unit under
`/etc/systemd/system/`, and the launcher as `/usr/local/bin/waydroid-sensord`.
The launcher is Waydroid's existing sensor discovery/start hook. Set
`waydroid.stub_sensors_hal=0` in the configuration's `[properties]` and generated
base properties; reload systemd and restart the container and user session.

For phone rotation, preserve existing Android settings, then run in the guest:

```sh
wm fixed-to-user-rotation disabled
wm set-ignore-orientation-request false
wm user-rotation free
settings put system accelerometer_rotation 1
```

The host `--probe` mode observes SSC events for eight seconds and leaves its
subscriptions closed. Android validation must check real finite samples and
increasing timestamps through the public SensorManager API, not merely sensor
names in dumpsys. The temporary Android test application is not part of this
runtime package.
