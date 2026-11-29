// SPDX-License-Identifier: GPL-3.0-only
// Native SSC backend for the Waydroid HIDL transport.
#pragma once
#include <gbinder.h>
#include <gutil_log.h>
#include <glib-unix.h>
#include <vector>
#include <deque>
#include "hybrisbindertypes.h"

namespace waydroid::sensors::implementation {
struct SSCDevice;
struct Sensors {
    Sensors();
    std::vector<sensor_t> getSensorsList();
    int activate(int32_t handle, bool enabled);
    int batch(int32_t handle, int64_t samplingPeriodNs);
    std::vector<sensors_event_t> poll(int32_t maxCount, int *err);
    int flush(int32_t handle);
    void killLoops();
private:
    SSCDevice *device;
};
}
