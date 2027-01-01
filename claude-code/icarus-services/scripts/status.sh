#!/bin/sh
set -eu
BASE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
pid=""
[ -f "$BASE/state/daemon.pid" ] && pid=$(cat "$BASE/state/daemon.pid")
if [ -n "$pid" ] && [ -r "/proc/$pid/cmdline" ] && tr '\0' ' ' <"/proc/$pid/cmdline" | grep -qF "$BASE/app.py daemon"; then
  echo "process: running pid $pid"
else
  echo "process: not running (pid file)"
fi
/usr/bin/python3 - <<'PY'
import json, urllib.request
try:
    with urllib.request.urlopen("http://127.0.0.1:8765/health", timeout=5) as r:
        d = json.load(r)
    print("dashboard: ok, snapshots:", len(d["snapshots"]),
          "alerts:", len(d["alerts"]),
          "health:", {h["component"]: h["last_ok"] for h in d["health"]})
except Exception as e:
    print("dashboard: unreachable:", e)
PY
