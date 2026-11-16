#!/usr/bin/python3 -B
# SPDX-License-Identifier: MIT
"""Wait for SSC and usable sensor discovery before starting the desktop proxy."""
import ctypes
import subprocess
import sys
import time


def probe_accelerometer():
    # libssc already implements the SUID/attribute protocol. Do not open a
    # sampling stream here: discovering a sensor is sufficient for readiness.
    ssc = ctypes.CDLL("libssc.so.2")
    gobject = ctypes.CDLL("libgobject-2.0.so.0")
    create = ssc.ssc_sensor_accelerometer_new_sync
    create.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    create.restype = ctypes.c_void_p
    gobject.g_object_unref.argtypes = [ctypes.c_void_p]
    sensor = create(None, None)
    if not sensor:
        return 1
    gobject.g_object_unref(sensor)
    return 0


if sys.argv[1:] == ["--probe"]:
    sys.exit(probe_accelerometer())

deadline = time.monotonic() + 45
while time.monotonic() < deadline:
    try:
        result = subprocess.run(["/usr/bin/qrtr-lookup"], capture_output=True, timeout=2)
        for line in result.stdout.splitlines():
            fields = line.split()
            if len(fields) >= 5 and fields[:2] == [b"400", b"1"]:
                # Service 400 appears before the sensor registry is populated
                # during SSR. A proxy started in that window publishes no
                # sensors and otherwise never retries its device discovery.
                probe = subprocess.run([sys.executable, "-B", __file__, "--probe"],
                                       capture_output=True, timeout=5)
                if probe.returncode == 0:
                    print("SSC QMI service and accelerometer discovery are ready")
                    sys.exit(0)
                break
    except subprocess.TimeoutExpired:
        pass
    time.sleep(0.5)
print("SSC service or accelerometer discovery did not become ready", file=sys.stderr)
sys.exit(1)
