#!/bin/sh
set -eu
exec python3 "$(dirname "$0")/scripts/build-kernel.py" "$@"
