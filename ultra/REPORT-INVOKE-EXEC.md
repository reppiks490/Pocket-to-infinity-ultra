# ULTRA Phase 4 — pocket.py invoke entrypoint exec wiring (2026-12-29)

## Gap found
`pocket.py invoke --run` only recognized wave1 entrypoints
(`type:activated_venv`, `venv_python`, `name`). Wave U1 flipped 103 records
with `type:python_venv`, `python`, `package` — every U1 item was refused as
"not activated/invocable" (baseline verified on duckdb 7866, exit 0).
Also: refusals carried no blocker and exited 0; no timeout handling
(traceback on expiry); trailing entrypoint args were rejected by argparse;
registry reads took a write-capable connection.

## Fix (pocket.py only + 2 registry blocker rows; backups first)
Backups: `pocket.py.bak-pre-ultra4-invoke`,
`ultra/catalog-pre-invoke-exec-backup.sqlite` (sqlite backup API).
- Normalized venv entrypoint accepts both shapes (+ future U2 flips using
  either); python/smoke paths must lexically sit under `activated/`
  (lexical, not resolved — venv python symlinks to system interpreter).
- `--run` execs venv smoke: scrubbed env (PATH/HOME/LANG/TMPDIR/
  XDG_CACHE_HOME/PYTHONNOUSERSITE/PYTHONDONTWRITEBYTECODE only — no
  keys/tokens/proxies), HOME+TMPDIR created under `activated/<name>/`
  (home disk, not 512M /tmp), stdin closed, cwd = activated dir.
- `--timeout SECONDS` (default 300): process-group SIGKILL on expiry,
  `timed_out:true`, exit 124, partial output kept.
- Exit codes: 0 ok/info, 2 ambiguous name, 3 refused, 4 entrypoint
  broken/missing, 124 timeout, else entrypoint's own code.
- Refusals return `run_refusal{reason,invoke_status,blocker (exact
  registry text),entrypoint_types}` + legacy `run_error` string.
  muse-native / public-API / no-venv invocable_now refused with route
  guidance, not exec'd. Ambiguous duplicate names refused for --run.
- Registry reads read-only (`mode=ro`, 30s busy timeout) — safe against
  concurrent activation-wave writers; no entrypoint rows rewritten.
- Registry: appended exact HARD BLOCK text to mlfinlab (7879, proprietary
  license, owner decision) and evilginx2 (7887, phishing, never) under
  BEGIN IMMEDIATE; both stay quarantined.

## Verification (live, synthetic/offline, fake parent API keys set)
All 30 distinct activated venvs (110 records; static audit 110/110 paths
exist) executed via `pocket.py invoke <idx> --run`, exit 0 each:
wave1 vectorbt 7925 (20.0s), nautilus 7908, ccxt 7844, edgartools 7864,
openbb 7917 (39.6s, scrubbed env); U1 duckdb 7866, polars 7924, langgraph
7891, optuna 7919, mcp 8457, backtrader 7898, databento 7857, pydantic-ai
4751 + dlt 4977 (via shared skill records), alpaca-py 7826, bytewax 7843,
cvxpy 7854, financedatabase 7882, hftbacktest 7912, litellm 7841,
openai-agents 8467, purgedcv 7890, pyqlib 7900, river 7914, ruptures
7863, scikit-learn 8482, shap 7955, statsforecast 7911, tsfresh 7842,
yfinance 7937. Parent FAKE_API_KEY/OPENAI_API_KEY absent from child env.
Refusals exit 3 with exact blocker: mlfinlab 7879, evilginx2 7887,
TradingAgents 9327 (quarantined frontier), Pocket itself 8515,
muse-native 1164, public-api 1238. Timeout `--timeout 0.01` → 124.
Extra args (`-- --some-arg x`, plain) pass through; by-name lookup works;
`counts` regression OK (9,346 total).

## Remaining gaps
- `--run` runs the smoke/health entrypoint only; real work uses the venv
  python from `exec.entrypoint.python` directly (by design — no generic
  arbitrary-code exec surface added).
- Non-venv invocable classes (muse-native 676, public-API 60, gateway
  tools) still route outside pocket.py invoke; not exec'd here.
- U2 items will work unchanged if flipped with either venv shape; a new
  entrypoint type (service/binary/JS) needs a new runner branch + vet.
- Slow smokes: openbb ~40s, vectorbt ~20s — keep default timeout ≥300s
  for full sweeps.

## Hardening addendum (2026-12-30)

Base source commit: `4817512a95f8b2997182c30ae8e22b25722d3fc2`.

The checked-in source now puts `invoke --run` behind a fail-closed Linux
Bubblewrap boundary. It requires `bwrap`, disables networking and Linux
capabilities, creates a PID/IPC/UTS namespace, exposes OS runtime files
read-only, exposes only the selected `activated/<item>` directory read-only,
and gives the smoke a private writable HOME and TMPDIR inside that item.
The child receives a fixed environment allowlist; host keys, tokens, proxies,
the host HOME, and arbitrary caller arguments are excluded. CPU time, open
file count, core dumps, and captured output are bounded. JSON receipts contain
the smoke script SHA-256 and output digests, not raw output; they state
`trading_authorized:false` and `external_actions:false`.

Registry paths now support absolute archive paths and project-relative paths.
The interpreter must resolve to a Python executable; smoke symlinks and path
escapes are rejected; HOME must remain inside the activation item. A source
checkout without the archive body now returns an actionable restore message.

Verification on this checkout: `python3 -m py_compile pocket.py
tests/test_pocket_invoke.py` and `python3 -m unittest discover -s tests -v`
passed (8 tests). The tests used only small synthetic scripts authored in the
test suite. They verified both registry shapes, traversal and symlink refusal,
parent-key scrubbing, host-file isolation, lack of non-loopback interfaces,
timeout cleanup, output bounds, argument refusal, and the missing-registry message. No
downloaded Pocket package was installed, imported, built, or executed here.
The archive body and registry are not present in this Git checkout, so the
historical 110 activated records were not rerun under the stronger sandbox.
Bubblewrap is now a runtime prerequisite for `--run`; without it, invocation
fails closed with exit 3.
