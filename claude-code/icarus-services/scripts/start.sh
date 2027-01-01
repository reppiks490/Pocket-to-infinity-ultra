#!/bin/sh
# Start the daemon in the background (fallback when systemd unit is not installed).
set -eu
BASE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$BASE/logs" "$BASE/state"
# Verify the pid is actually this daemon: after a VM replacement the pid
# file can point at a reused pid belonging to an unrelated process.
if [ -f "$BASE/state/daemon.pid" ]; then
  pid=$(cat "$BASE/state/daemon.pid")
  if [ -n "$pid" ] && [ -r "/proc/$pid/cmdline" ] && tr '\0' ' ' <"/proc/$pid/cmdline" | grep -qF "$BASE/app.py daemon"; then
    echo "already running pid $pid"; exit 0
  fi
fi
nohup /usr/bin/python3 "$BASE/app.py" daemon >>"$BASE/logs/daemon.log" 2>&1 &
echo $! > "$BASE/state/daemon.pid"
echo "started pid $!"
