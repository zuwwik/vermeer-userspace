#!/bin/sh
set -eu
exec "$(dirname "$0")/../build.sh" --components fingerprint-backend "$@"
