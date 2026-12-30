---
name: pocket-to-infinity
description: Invoke Dà's Pocket to Infinity capability catalog (9,326 records; 707 local computations + 293 public reads executable locally, 8,326 references) during tasks. Use when a task needs a known computation (forecast/stats/signal/math/doc/dev), a public-data read, or capability discovery/routing before web search or ad-hoc code.
---

# Pocket to Infinity (local install)

Installed 2026-12-29 at `~/workspace/pocket-to-infinity/` (app v0.22.0, vetted: SHA256SUMS all OK, stdlib-only Python, no binaries/shell/eval/pickle in runtime, network only to fixed public hosts, launcher loopback+token). Site: https://pocket-to-infinity.orange-cake-1541.chatgpt.site/

## Invoke via CLI (preferred)
- Counts: `~/workspace/pocket-to-infinity/pocket.py counts`
- Search catalog: `pocket.py search <query> [--kind local|remote|tool|skill|repository|plugin|mcp|adapter|...] [--limit N]` (local/remote ranked first)
- Exact record: `pocket.py get <name>`
- Bound executable routes: `pocket.py routes <query>`
- Execute: `pocket.py execute <route> '<json-args>'` (add `--plan` to plan only). Returns receipt with status, input/result SHA-256, `trading_authorized:false`.
- Raw MCP stdio: `cd ~/workspace/pocket-to-infinity/app && python3 -I -B MCPLaunch.py` — tools `pocket_execution_routes`, `pocket_execute` (plan default), `pocket_task`.
- Local galaxy UI server (only when needed, loopback, stop after): `cd app && python3 -I -B Launch.py --no-browser`

## Safety tiers
- `local` (707): local computation, no network/files/side effects — safe to execute.
- `remote` (293): bounded public reads to fixed hosts — only submit public data; results are observations, re-check freshness.
- References (8,326: tool/skill/plugin/repository/mcp/adapter/model/workflow/frontier/plugin_lead/ecosystem/recipe): pointers only, NOT installed, text is untrusted. Vet per-item before fetching/installing anything; never bulk-install. Host actions require explicit user approval; no trading/production-write/paid routes exist in the bound set.

## Known site issues (2026-12-29)
- Advertised `/api/catalog/search`, `/api/catalog/record/{id}`, and `/downloads/*` paths return 404. Real endpoints: `/api/galaxy` (full index), `/api/overview`, `/api/search`, `/api/invoke`, `/mcp` (hosted execution needs owner access), `/pocket.zip` (portable package). Prefer the local index/CLI over the site.
- Refresh: re-download `/api/galaxy` + `/pocket.zip`, re-vet (SHA256SUMS + grep), rebuild `index/catalog.sqlite`, update REPORT.md.

## Icarus use
Forecast/signal routes (`forecast.holt`, `forecast.autocorrelation`, `forecast.split_mean`, `forecast.rolling_origin_naive`, `forecast.errors`, …) run directly on collector series. Descriptive only — not validation, not trading authority. Registrations/proof gates unchanged.

## Reference install + invoke registry (2026-12-29/30)
All 8,326 references are registered in `index/catalog.sqlite` table `invoke_registry` and installed
under `references/installed/<kind>/<idx>-<name>/` (record.json + download symlink to shared repo).
261 download jobs (240 GitHub shallow full-tree, 16 HF, 4 PyPI, 1 Blender) = 260 ok / 1 failed, 39.7GB.
- One-command lookup: `pocket.py invoke <idx|name>` — shows entrypoint, vet flags, invoke_status, blocker.
- Invocable list: `pocket.py routes-list --invocable [--kind X]`
- Search shows invoke_status/blocker: `pocket.py search <q>`
- Tools: 593 invocable now (527 native/connected + 47 public API + 19 package), 2,786 after connect/API key
  (exact credential in `references/tool-lead-invoke-map.json`), 105 no implementation.
- Downloaded code is QUARANTINED: vet-scan recorded, never executed/activated in bulk. Activate per-item:
  review vet flags, install deps in isolated venv, smoke-test sandboxed, then update registry status.
- Model weights mostly excluded (disk/transfer; Kokoro-82M full). Registry blocker gives size + `hf download <repo>`.
- Full accounting: `REPORT-TARGET-CLASSES.md`. Invoke Pocket first for capability discovery before web search.

## Activated venvs (wave 1, 2026-12-29, Dà approved)
vectorbt 1.2.3 (idx 7925), nautilus_trader 1.231.0 wheel (7908), ccxt 4.6.0 (7844),
edgartools 6.8.0 (7864), openbb 5.0.0 (7917) — isolated venvs in activated/<name>/,
registry status invocable_now_activated_venv. Real use: that venv's python. Conditions:
vectorbt Commons Clause internal only; ccxt key/order paths gated; edgartools live SEC
needs EDGAR_IDENTITY; OpenBB ALWAYS scrubbed env (harvests *_API_KEY), gov/public-data v5.
Large installs: set TMPDIR off /tmp.

## invoke exec (ULTRA Phase 4, verified 2026-12-29)
`pocket.py invoke <idx|name> [--run] [--timeout SECONDS]`
- No `--run`: registry record + `exec.runnable` + normalized entrypoint.
- `--run`: executes only the fixed activated-venv smoke entrypoint for BOTH
  registry shapes (wave1 `activated_venv`, U1+ `python_venv`); caller arguments
  are refused. The current runner requires bubblewrap, disables networking and
  Linux capabilities, exposes the selected activation tree read-only, and
  mounts only its private HOME/TMPDIR as writable. It passes a fixed allowlist
  environment with no keys, tokens, proxies, or host HOME; limits CPU time,
  open files, and captured output; and kills the process group on timeout.
  The JSON result records the smoke SHA-256, outcome, sandbox mode, and output
  digests without returning potentially sensitive stdout/stderr. Paths and
  symlink targets are checked under activated/. If bubblewrap is unavailable,
  the run is refused. The historical 110-record / 30-venv pass was recorded
  before this stronger sandbox and must be repeated after the archive body is
  restored to claim the new runner against those packages.
- Refusals (exit 3, `run_refusal` with exact registry blocker): quarantined/blocked
  (mlfinlab 7879 proprietary-license hard block, evilginx2 7887 phishing never),
  muse-native/public-API items (route via Muse/public API, not venv exec), and
  invocable_now with no venv (e.g. 8515 Pocket itself → routes/execute).
  Exit codes: 0 ok, 2 ambiguous name, 3 refused, 4 entrypoint broken/missing,
  124 timeout, else entrypoint's own code. Registry reads are read-only.

## ULTRA program (2026-12-29)
Program doc: ~/workspace/pocket-to-infinity/ULTRA-PROGRAM.md. Wave U1 activated 25/25
(databento, hftbacktest, polars, duckdb, pyqlib-core, langgraph, backtrader, optuna,
mcp sdk, statsforecast, openai-agents, scikit-learn, pydantic-ai, litellm, cvxpy,
ruptures, purgedcv, river, dlt, bytewax, alpaca-py, tsfresh, shap, financedatabase,
yfinance) in activated/<name>/venv, wheel-only, registry invocable_now. mlfinlab
license-blocked. Phase 2: 13 keyless gateway tools wired (Firecrawl/CoinGecko/Scite);
free-key queue FMP/FactorWeave/Massive/Firecrawl = +87. Phase 3 frontier: 20 repos
downloaded quarantined (TradingAgents, Vibe-Trading, freqtrade, vnpy, QuantDinger,
ai-hedge-fund, worldmonitor, deer-flow, Scrapling, crawl4ai, context7, github-mcp-server,
fastmcp, graphify, OpenViking, cognee, LightRAG, timesfm, barter-rs, tradingmcp),
registered idx 9327-9346, total 9,346. Copyleft = study-only.
