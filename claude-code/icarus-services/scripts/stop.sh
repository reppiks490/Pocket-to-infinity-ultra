#!/bin/sh
set -eu
BASE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [ -f "$BASE/state/daemon.pid" ]; then
  PID=$(cat "$BASE/state/daemon.pid")
  if kill -0 "$PID" 2>/dev/null; then kill "$PID"; echo "stopped $PID"; else echo "not running"; fi
  rm -f "$BASE/state/daemon.pid"
else
  echo "no pid file"
fi
