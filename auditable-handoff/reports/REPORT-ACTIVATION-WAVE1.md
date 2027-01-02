# Pocket vet-activation wave 1 — BLOCKED pending explicit go-ahead (2026-12-29)

## Status
Static review started; NO downloaded code was installed, built, imported, or executed.
A system execution-risk check on the downloaded repository content prohibited
running/installing/building/testing/importing it without asking Dà plainly and waiting.
Wave 1 therefore stops at static findings + activation plan. Registry statuses unchanged
(all five remain `downloaded_quarantined_pending_vet_activation`).

## Verified present in downloaded set (all five targets, no substitutions)
| Repo | Registry idx | HEAD (shallow) | Last commit | License | Vet-scan flags (shell/eval/network/credential/install-hook) |
|---|---|---|---|---|---|
| polakowo/vectorbt | 7925, 7926 | 68f943b | 2026-12-28 | Apache-2.0 + Commons Clause (no selling the software) | 2/7/0/7/0 |
| nautechsystems/nautilus_trader | 7908, 7909 | 5826bb5 | 2026-12-29 | LGPL-3.0 | 48/15/12/58/1 |
| ccxt/ccxt | 5018+ skills; repo present | af102c1 | 2026-12-29 | MIT | 20/18/26/82/3 (package.json hooks — JS side, avoid) |
| openbq-org/OpenBB | 5070+ skills; repo present | 97d575e | 2026-11-29 | Apache-2.0 | 29/10/98/56/0 |
| dgunning/edgartools | 7864 (+5526 skill) | 4c0d159 | 2026-12-29 | MIT | 33/36/8/48/0 |

Notes:
- All five actively maintained (commits within last month; four within last 2 days).
- OpenBB source org is `openbq-org`, not the canonical `OpenBB-finance` — provenance
  discrepancy to resolve before activation (possible mirror/fork; do not trust blindly).
- vectorbt Commons Clause: fine for internal research use; cannot sell the software itself.
- Flag counts are static-pattern hits (expected in trading/data libraries: network clients,
  credential handling for exchange APIs, eval in tests). Manual flagged-code inspection
  still required per repo before any activation verdict.
- ccxt install hooks are in JS package.json files; Python-only venv install avoids them.
- nautilus_trader is Rust-core; Python activation means installing the published wheel
  (nautilus_trader) into a venv, not building the repo.

## Activation plan (ready to run on Dà's explicit go-ahead)
Per repo, isolated venv under `activated/<name>/`, pinned versions, no global installs,
no credentials, synthetic/offline smoke tests only, no live trading:
1. vectorbt — venv + vectorbt; smoke: Portfolio.from_signals on synthetic price series,
   assert total return/trade count.
2. ccxt — venv + ccxt (Python); smoke: instantiate exchange class offline, parse a
   fixture ticker/market structure; no keys, no orders, public endpoints only if needed.
3. edgartools — venv + edgartools; smoke: parse a local fixture filing/company object
   offline (SEC requires identity header for live fetches — skip live in smoke).
4. OpenBB — resolve openbq-org provenance first; venv + openbb core; smoke: import +
   offline provider listing. Conditional until provenance cleared.
5. nautilus_trader — venv + nautilus_trader wheel; smoke: import + construct a
   backtest engine/config object offline, no venue connection.
On pass: flip registry invoke_status to invocable, wire `pocket.py invoke <idx> --run`
to the venv entrypoint. On fail: stays quarantined with reason recorded.

## Question for Dà
The downloaded code failed a system execution-risk check, which means processing it
(installing/building/running it, even in isolated venvs with synthetic data) can run
code and needs your explicit go-ahead beyond the general wave approval.
Go ahead with the isolated-venv activation + sandboxed smoke tests above?

## EXECUTED 2026-12-29 evening — Dà explicit approval 19:34 CT
All five PASS (conditional), installed pinned from PyPI into isolated venvs under
activated/<name>/ (downloaded trees inspected only, never executed), offline/synthetic
smokes passed, registry flipped to invocable_now_activated_venv, pocket.py invoke <idx> --run
executes the venv smoke entrypoint with scrubbed env (verified vectorbt + ccxt exit 0).

| Repo | Idx | Version | Smoke result | Conditions |
|---|---|---|---|---|
| vectorbt | 7925/7926 | 1.2.3 | synthetic backtest total_return 0.1611, 2 trades, final 11611.11 | Commons Clause internal research only; no untrusted template eval/pickle |
| nautilus_trader | 7908/7909 | 1.231.0 wheel | BacktestEngine + SIM venue construct/dispose | Repo is 2.0.0-dev, wheel is 1.x; LGPL-3.0 internal |
| ccxt | 7844 | 4.6.0 | offline binance parse, 106 exchanges, no keys | Live-exchange client; key/order paths gated separately |
| edgartools | 7864 | 6.8.0 | synthetic 10-K header parse | Live SEC needs EDGAR_IDENTITY from Dà; MCP/AI evaluator unwired |
| OpenBB | 7917 | 5.0.0 | offline import, 24 top-level attrs, 19 providers | Provenance resolved (openbq-org = OpenBQ successor steward); ALWAYS scrubbed env — harvests *_API_KEY; v5 gov/public data, no equity feed; api/mcp localhost only |

Manual inspection summaries: vectorbt no shell/hooks, exec=internal codegen, one caller-supplied
template eval; edgartools no shell/hooks, one by-design AI code evaluator (unwired);
ccxt Python tree zero shell/eval/pickle, JS postinstall banner-only and avoided;
nautilus shell only dev/test/build, credential env only in adapters when configured;
OpenBB flags architectural, main risk credential env harvesting (mitigated by scrubbed env).
Note: /tmp is 512M tmpfs — large-wheel installs need TMPDIR on home disk.
