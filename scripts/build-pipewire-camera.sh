#!/bin/sh
set -eu
exec "$(dirname "$0")/../build.sh" --components pipewire-camera "$@"
