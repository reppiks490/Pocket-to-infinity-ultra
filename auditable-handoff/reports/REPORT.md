# Pocket to Infinity — wire-in receipts (2026-12-29)

## Downloads (~/workspace/pocket-to-infinity/downloads/)
Advertised `/downloads/pocket-to-infinity-catalog.json|sqlite|local-server-linux.zip` and `/api/catalog/search|record/{id}` all return **404**. Real artifacts fetched instead:
- `galaxy.json` 3.0M (GET /api/galaxy) sha256 e0fabb0833825d8393daf90659efd67c69d81b0452c35756a2fe6000fe66c550
- `pocket.zip` 4.8M (GET /pocket.zip, portable plugin v0.22.0, 283 files) sha256 268031247bcc6e56892505d425a476145cbe23e20ca659e27a20acd478ec816a
- `ai-catalog.json` 982B sha256 7001db556e3197e7b7d14035a4f19c4715fcaf057128547087375c5325ffc99a
- `openapi.json` 1.7K sha256 75e3510f37b4460c929464faf0a6c5ec973f16d1a6047fcbffa963397ed82931
- `overview.json` 542B sha256 b3bc82b184897b8662d459cf8cd237ba6ca431fca64667504f25f7318387b955

## Vet verdict: PASS (before running anything)
- `sha256sum -c SHA256SUMS.txt`: all files OK.
- No binaries/executables; Python 3.10+ stdlib only, no install hooks/requirements.
- Runtime: no os.system/eval/exec/pickle; subprocess only in verify/bench scripts and an MCP client (argv, shell=False, env allowlist). Env access only allowlisted proxy/SSL/PATH-style vars.
- Network: https to fixed public hosts per route (executor allowlist: pocket site, api.github.com, huggingface.co; other public-read modules hard-code their provider hosts), redirects refused, response size capped.
- Launch.py binds 127.0.0.1 ephemeral port, per-run token, Host/Origin checks, CSP; MCP is stdio, no listener. Receipts state production_write/paid/trading_authorized=false.

## Install
- App: `~/workspace/pocket-to-infinity/app/` (staging copy kept in `staging/pocket/`)
- CLI: `~/workspace/pocket-to-infinity/pocket.py` (counts/search/get/routes/execute via MCP stdio, proxy env allowlisted)
- MCP: `cd ~/workspace/pocket-to-infinity/app && python3 -I -B MCPLaunch.py` (tools: pocket_execution_routes, pocket_execute, pocket_task)
- UI server (not left running): `cd app && python3 -I -B Launch.py --no-browser`
- Skill: `~/workspace/custom-skills/pocket-to-infinity/SKILL.md`

## Index (index/catalog.sqlite, 3.5M)
Total 9,326 = local 707 + remote 293 (executable 1,000; ROUTE-INVENTORY bound_routes=1000, local_compute 707/public_read 293) + references 8,326 (tool 3484, skill 3334, plugin_lead 654, plugin 400, repository 153, adapter 89, ecosystem 82, frontier 68, mcp 38, model 16, workflow 7, recipe 1). References indexed/classified only — not fetched/installed; per-item vet on demand.

## Executable tests (all EXECUTED, sanity-checked)
- forecast.holt [3,5,7,9] a=.5 b=.4 h=3 → level 9, trend 2, forecast [11,13,15] ✓
- forecast.seasonal_naive [1..5] p=3 h=5 → [3,4,5,3,4] ✓
- forecast.errors actual[1,4,3] pred[2,2,4] → MAE 1.333, RMSE 1.414, bias 0 ✓
- math.summary [1,4,6,9,10] → mean/median 6, pstdev 3.286 ✓
- github.repository reppiks490/Icarus-engine (public read) → private:false, main, pushed 2026-12-29T23:01:14Z ✓ (first attempt PROVIDER_FAILED until proxy env allowlisted in CLI)

## Icarus task test
ES hourly last-price buckets (48, from icarus-services collector snapshots; 7488.0 → 7452.0):
- forecast.holt (a=.5,b=.3,h=4): level 7449.29, trend −1.22/hr, forecast 7448.07/7446.85/7445.63/7444.41
- forecast.autocorrelation lags1-5: 0.779/0.648/0.507/0.333/0.240
- forecast.split_mean: split at 42, left mean 7470.73 → right 7451.92 (regime drop in last ~6h)
- forecast.rolling_origin_naive (min_train 24,h=2): MAE 4.78/6.61, RMSE 5.67/8.15 (23 origins)
- Capability routing: `search backtest` surfaced reference-only leads (edgepilot-research skill, trader-backtest archived, FactorWeave/Unusual Whales tools) — none installed, vet-on-demand.
Vs ad hoc: same math without writing/validating throwaway code, stable route IDs + hashed receipts, ~50-100ms/route. Descriptive only — not a forecast claim, not validation, no trading authority.

## Blockers / notes
- Site docs vs reality mismatch (404s above) — Dà may want to fix panel/API/download links.
- Hosted /mcp execution requires owner access; local MCP covers bound routes.
- No server left running; no GitHub writes; no Astra paths touched.
