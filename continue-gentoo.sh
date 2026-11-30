#!/bin/sh
set -eu
exec python3 "$(dirname "$0")/scripts/continue-gentoo.py" "$@"
