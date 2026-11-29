// SPDX-License-Identifier: GPL-3.0-only
// Real SSC samples use the axes of Waydroid's current Wayland display and SI units.
#include "Sensors.h"
extern "C" {
#include <libssc.h>
#include <libssc-sensor-magnetometer.h>
}
#include <algorithm>
#include <cmath>
#include <ctime>
#include <cstdio>
#include <sys/stat.h>
#include <wayland-client.h>
#include <cstdlib>

namespace waydroid::sensors::implementation {
struct SSCDevice;
struct Channel {
    SSCDevice *device;
    GObject *object = nullptr;
    int handle, type;
    const char *name, *typeName;
    bool desired = false, opened = false, busy = false;
    int64_t period = 20000000, last = 0;
    int64_t retryAt = 0;
    void (*create)(GCancellable *, GAsyncReadyCallback, gpointer);
    gpointer (*createFinish)(GAsyncResult *, GError **);
    GCallback measurement;
    void (*open)(gpointer, GCancellable *, GAsyncReadyCallback, gpointer);
    gboolean (*openFinish)(gpointer, GAsyncResult *, GError **);
    void (*close)(gpointer, GCancellable *, GAsyncReadyCallback, gpointer);
    gboolean (*closeFinish)(gpointer, GAsyncResult *, GError **);
};
struct SSCDevice {
    Channel channels[5]{};
    std::deque<sensors_event_t> queue;
    bool killed = false;
    ino_t endpoint = 0;
    int transform = WL_OUTPUT_TRANSFORM_NORMAL;
    wl_output *output = nullptr;
    wl_display *display = nullptr;
};
static void outputGeometry(void *p, wl_output *, int32_t, int32_t, int32_t,
                           int32_t, int32_t, const char *, const char *, int32_t transform) {
    auto d = static_cast<SSCDevice *>(p);
    d->transform = transform;
    g_message("Wayland output transform=%d; matching SSC axes to the display", transform);
}
static const wl_output_listener outputListener = {
    outputGeometry,
    [](void *, wl_output *, uint32_t, int32_t, int32_t, int32_t) {},
    [](void *, wl_output *) {},
    [](void *, wl_output *, int32_t) {},
    [](void *, wl_output *, const char *) {},
    [](void *, wl_output *, const char *) {},
};
static void registryGlobal(void *p, wl_registry *registry, uint32_t name,
                           const char *interface, uint32_t version) {
    auto d = static_cast<SSCDevice *>(p);
    if (!d->output && !strcmp(interface, wl_output_interface.name)) {
        d->output = static_cast<wl_output *>(wl_registry_bind(registry, name,
                                       &wl_output_interface, std::min(version, 4u)));
        wl_output_add_listener(d->output, &outputListener, d);
    }
}
static const wl_registry_listener registryListener = {
    registryGlobal, [](void *, wl_registry *, uint32_t) {},
};
static gboolean dispatchWayland(gint, GIOCondition condition, gpointer p) {
    auto d = static_cast<SSCDevice *>(p);
    if ((condition & (G_IO_ERR | G_IO_HUP)) || wl_display_dispatch(d->display) < 0) {
        g_warning("Wayland display disconnected; restarting sensor bridge");
        std::_Exit(75);
    }
    return G_SOURCE_CONTINUE;
}
static int64_t boottime() {
    timespec ts{};
    clock_gettime(CLOCK_BOOTTIME, &ts);
    return int64_t(ts.tv_sec) * 1000000000 + ts.tv_nsec;
}
static void enqueue(SSCDevice *d, const sensors_event_t &e) {
    if (d->queue.size() == 1024) d->queue.pop_front();
    d->queue.push_back(e);
    g_main_context_wakeup(nullptr);
}
static void sample(Channel *c, float x, float y = 0, float z = 0) {
    if (!c->desired || !std::isfinite(x) || !std::isfinite(y) || !std::isfinite(z)) return;
    int64_t now = boottime();
    if (c->type <= SENSOR_TYPE_GYROSCOPE && now - c->last < c->period) return;
    sensors_event_t e{};
    e.timestamp = std::max(now, c->last + 1);
    e.sensorHandle = c->handle;
    e.sensorType = c->type;
    // Waydroid resizes its native display with the compositor. Its natural
    // reference frame therefore also changes on KDE rotation. Rotate all
    // three vector sensors together so Android does not apply that turn twice.
    if (c->type <= SENSOR_TYPE_GYROSCOPE) {
        const float oldX = x;
        switch (c->device->transform) {
        case WL_OUTPUT_TRANSFORM_90: x = y; y = -oldX; break;
        case WL_OUTPUT_TRANSFORM_180: x = -x; y = -y; break;
        case WL_OUTPUT_TRANSFORM_270: x = -y; y = oldX; break;
        default: break;
        }
    }
    e.u.vec3 = {x, y, z, ACCURACY_MEDIUM};
    c->last = e.timestamp;
    enqueue(c->device, e);
}
static void vectorSample(gpointer source, float x, float y, float z, gpointer p) {
    auto c = static_cast<Channel *>(p);
    if (source == c->object) sample(c, x, y, z);
}
static void scalarSample(gpointer source, float x, gpointer p) {
    auto c = static_cast<Channel *>(p);
    if (source == c->object) sample(c, x);
}
static void proximitySample(gpointer source, gboolean near, gpointer p) {
    auto c = static_cast<Channel *>(p);
    if (source == c->object) sample(c, near ? 0.f : 5.f);
}
static void transition(Channel *c);
static void opened(GObject *source, GAsyncResult *result, gpointer p) {
    auto c = static_cast<Channel *>(p);
    GError *err = nullptr;
    bool success = c->openFinish(source, result, &err);
    if (source != c->object) { g_clear_error(&err); return; }
    c->opened = success;
    c->busy = false;
    if (err) {
        g_warning("SSC %s open failed: %s", c->name, err->message);
        g_error_free(err);
        c->retryAt = boottime() + 2000000000;
        return;
    }
    transition(c);
}
static void closed(GObject *source, GAsyncResult *result, gpointer p) {
    auto c = static_cast<Channel *>(p);
    GError *err = nullptr;
    c->closeFinish(source, result, &err);
    if (source != c->object) { g_clear_error(&err); return; }
    if (err) { g_warning("SSC %s close: %s", c->name, err->message); g_error_free(err); }
    c->opened = false;
    c->busy = false;
    transition(c);
}
static void transition(Channel *c) {
    if (!c->object || c->busy || c->opened == c->desired || boottime() < c->retryAt) return;
    c->busy = true;
    if (c->desired) c->open(c->object, nullptr, opened, c);
    else c->close(c->object, nullptr, closed, c);
}
static gboolean releaseOld(gpointer p) { g_object_unref(p); return G_SOURCE_REMOVE; }
static void retired(GObject *source, GAsyncResult *result, gpointer p) {
    auto c = static_cast<Channel *>(p);
    GError *error = nullptr;
    c->closeFinish(source, result, &error);
    g_clear_error(&error);
    // libssc queues measurement signals on the main context without owning a
    // sensor reference. Drain those idles after disconnecting its report signal.
    g_idle_add_full(G_PRIORITY_LOW, releaseOld, source, nullptr);
}
static void discovered(GObject *, GAsyncResult *result, gpointer p) {
    auto c = static_cast<Channel *>(p);
    GError *error = nullptr;
    c->object = static_cast<GObject *>(c->createFinish(result, &error));
    c->busy = false;
    if (error) { g_warning("Rediscover %s: %s", c->name, error->message); g_error_free(error); }
    if (c->object) {
        g_signal_connect(c->object, "measurement", c->measurement, c);
        transition(c);
    } else c->retryAt = boottime() + 3000000000;
}
static gboolean monitorEndpoint(gpointer p) {
    auto d = static_cast<SSCDevice *>(p);
    if (d->killed) return G_SOURCE_REMOVE;
    struct stat st{};
    if (stat("/dev/fastrpc-adsp", &st)) return G_SOURCE_CONTINUE;
    if (d->endpoint && d->endpoint != st.st_ino) {
        g_warning("ADSP endpoint replaced; rediscovering SSC channels");
        d->queue.clear();
        for (auto &c : d->channels) {
            if (!c.object) continue;
            auto old = c.object;
            c.object = nullptr; c.busy = false; c.opened = false; c.last = 0;
            c.close(old, nullptr, retired, &c);
        }
    }
    d->endpoint = st.st_ino;
    for (auto &c : d->channels) {
        if (!c.object && !c.busy && boottime() >= c.retryAt) {
            c.busy = true;
            c.create(nullptr, discovered, &c);
        } else if (c.object) transition(&c);
    }
    return G_SOURCE_CONTINUE;
}

#define INIT_CHANNEL(index, symbol, Type, kind, label, typeString, callback) do { \
    Channel &c = device->channels[index]; \
    c.device = device; c.handle = index; c.type = kind; c.name = label; c.typeName = typeString; \
    GError *error = nullptr; \
    c.object = G_OBJECT(ssc_sensor_##symbol##_new_sync(nullptr, &error)); \
    if (error) { g_warning("Discover %s: %s", label, error->message); g_error_free(error); } \
    c.open = reinterpret_cast<decltype(c.open)>(ssc_sensor_##symbol##_open); \
    c.openFinish = reinterpret_cast<decltype(c.openFinish)>(ssc_sensor_##symbol##_open_finish); \
    c.close = reinterpret_cast<decltype(c.close)>(ssc_sensor_##symbol##_close); \
    c.closeFinish = reinterpret_cast<decltype(c.closeFinish)>(ssc_sensor_##symbol##_close_finish); \
    c.create = ssc_sensor_##symbol##_new; \
    c.createFinish = reinterpret_cast<decltype(c.createFinish)>(ssc_sensor_##symbol##_new_finish); \
    c.measurement = G_CALLBACK(callback); \
    if (c.object) { \
        g_signal_connect(c.object, "measurement", G_CALLBACK(callback), &c); \
        g_message("SSC discovered %s (handle %d)", label, index); \
    } \
} while (0)

Sensors::Sensors() : device(new SSCDevice) {
    const char *socket = getenv("VERMEER_WAYLAND_SOCKET");
    device->display = wl_display_connect(socket ? socket : "/run/user/10000/wayland-1");
    if (!device->display) {
        g_warning("Cannot connect to the Wayland output for sensor axes");
        std::_Exit(75);
    }
    auto registry = wl_display_get_registry(device->display);
    wl_registry_add_listener(registry, &registryListener, device);
    if (wl_display_roundtrip(device->display) < 0 || wl_display_roundtrip(device->display) < 0)
        std::_Exit(75);
    g_unix_fd_add(wl_display_get_fd(device->display), GIOCondition(G_IO_IN | G_IO_ERR | G_IO_HUP),
                  dispatchWayland, device);
    INIT_CHANNEL(0, accelerometer, SSCSensorAccelerometer, SENSOR_TYPE_ACCELEROMETER,
                 "Vermeer SSC Accelerometer", "android.sensor.accelerometer", vectorSample);
    INIT_CHANNEL(1, gyroscope, SSCSensorGyroscope, SENSOR_TYPE_GYROSCOPE,
                 "Vermeer SSC Gyroscope", "android.sensor.gyroscope", vectorSample);
    INIT_CHANNEL(2, magnetometer, SSCSensorMagnetometer, SENSOR_TYPE_MAGNETIC_FIELD,
                 "Vermeer SSC Magnetometer", "android.sensor.magnetic_field", vectorSample);
    INIT_CHANNEL(3, light, SSCSensorLight, SENSOR_TYPE_LIGHT,
                 "Vermeer SSC Light", "android.sensor.light", scalarSample);
    INIT_CHANNEL(4, proximity, SSCSensorProximity, SENSOR_TYPE_PROXIMITY,
                 "Vermeer SSC Proximity", "android.sensor.proximity", proximitySample);
    struct stat st{};
    if (!stat("/dev/fastrpc-adsp", &st)) device->endpoint = st.st_ino;
    g_timeout_add(500, monitorEndpoint, device);
}
std::vector<sensor_t> Sensors::getSensorsList() {
    std::vector<sensor_t> out;
    for (auto &c : device->channels) {
        if (!c.object) continue;
        sensor_t s{};
        s.handle = c.handle; s.type = c.type; s.version = 1;
        auto str = [](GBinderHidlString &h, const char *v) { h.data.str = v; h.len = strlen(v); };
        str(s.name, c.name); str(s.vendor, "Vermeer / Qualcomm SSC");
        str(s.typeAsString, c.typeName); str(s.requiredPermission, "");
        s.power = 1.f;
        s.maxRange = c.type == 1 ? 156.9064f : c.type == 4 ? 34.9066f : c.type == 2 ? 2000.f : c.type == 5 ? 100000.f : 5.f;
        s.resolution = c.type <= 4 ? 0.001f : 1.f;
        if (c.type <= 4) { s.minDelay = 10000; s.maxDelay = 200000; }
        else s.flags = SENSOR_FLAG_ON_CHANGE_MODE;
        out.push_back(s);
    }
    return out;
}
int Sensors::activate(int32_t h, bool enabled) {
    if (h < 0 || h >= 5 || !device->channels[h].object) return RESULT_BAD_VALUE;
    auto &c = device->channels[h];
    c.desired = enabled;
    if (enabled) c.last = 0;
    else device->queue.erase(std::remove_if(device->queue.begin(), device->queue.end(),
         [h](const auto &e) { return e.sensorHandle == h; }), device->queue.end());
    transition(&c);
    return RESULT_OK;
}
int Sensors::batch(int32_t h, int64_t period) {
    if (h < 0 || h >= 5 || !device->channels[h].object || period < 0) return RESULT_BAD_VALUE;
    device->channels[h].period = std::clamp<int64_t>(period, 10000000, 200000000);
    return RESULT_OK;
}
std::vector<sensors_event_t> Sensors::poll(int32_t count, int *err) {
    std::vector<sensors_event_t> out;
    if (count <= 0) { *err = RESULT_BAD_VALUE; return out; }
    while (device->queue.empty() && !device->killed) g_main_context_iteration(nullptr, TRUE);
    while (!device->queue.empty() && out.size() < size_t(std::min(count, 128))) {
        out.push_back(device->queue.front()); device->queue.pop_front();
    }
    *err = RESULT_OK;
    return out;
}
int Sensors::flush(int32_t h) {
    if (h < 0 || h >= 5 || !device->channels[h].desired) return RESULT_BAD_VALUE;
    sensors_event_t e{};
    e.sensorHandle = h; e.u.meta.what = META_DATA_FLUSH_COMPLETE;
    enqueue(device, e);
    return RESULT_OK;
}
void Sensors::killLoops() {
    device->killed = true;
    for (auto &c : device->channels) if (c.object) { c.desired = false; transition(&c); }
    g_main_context_wakeup(nullptr);
}
}
