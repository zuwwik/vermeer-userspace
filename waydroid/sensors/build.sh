#!/bin/sh
set -eu
cd "$(dirname "$0")"
g++ -std=c++17 -O2 -g -Wall -Wextra -Wno-unused-parameter \
    service.cpp Sensors.cpp -o vermeer-waydroid-sensord \
    $(pkg-config --cflags --libs libgbinder libglibutil gio-unix-2.0 libssc wayland-client)
