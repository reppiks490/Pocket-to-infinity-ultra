#!/bin/bash
# Linux. Place all temporary data on the user's home disk. Never run body code.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
scratch="$(mktemp -d "$HOME/pocket-qa.XXXXXXXX")"
trap 'rmdir "$scratch" 2>/dev/null || true' EXIT
node_dir="$(dirname "$(command -v node)")"
# The smoke tests themselves open Bubblewrap network namespaces. Running this
# suite inside a second UID namespace would hide the root ownership of bwrap.
clean=(env -i HOME="$scratch" TMPDIR="$scratch" PATH="$node_dir:/usr/local/bin:/usr/bin:/bin" LANG=C.UTF-8)
"${clean[@]}" python3 -I -B -S -m unittest discover -s tests -v
"${clean[@]}" unshare --user --map-root-user --net bash -euo pipefail <<'ISOLATED'
node offline/forge/test.mjs
node offline/host.mjs manifest | cmp - offline/manifest.json
node tests/sweep.mjs | python3 -I -B -c '
import json,sys
actual=json.load(sys.stdin)
with open("reports/OFFLINE-SWEEP.json") as f:
    expected=json.load(f)
if actual!=expected:
    raise SystemExit("Results differ. Compare Node version, source and per-route hashes.")
print("Verified", actual["executed"], "offline executions and", actual["refused"], "negative controls against the ledger.")
'
ISOLATED
