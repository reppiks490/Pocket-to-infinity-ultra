#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3.10 or later is required to run this launcher."
    exit 1
fi
exec python3 -I -B ./Launch.py "$@"
