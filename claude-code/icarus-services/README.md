# Icarus services MVP

Always-on local stack for Dà, built 2026-12-10. Python 3 stdlib only.
**Read-only everywhere: no GitHub writes, no sign-in, no secrets in code/config/logs,
no live trading or broker arming.**

## Components (one daemon process, `app.py daemon`)

1. **Market collector** — every 60s, polls Yahoo Finance's public chart API
   (`query1.finance.yahoo.com/v8/finance/chart/<symbol>`, no key) for front-contract
   futures and stores timestamped snapshots in SQLite:
   ES (`ES=F`, CME), NQ (`NQ=F`, CME), YM (`YM=F`, CBOT), RTY (`RTY=F`, CME),
   gold (`GC=F`, COMEX), silver (`SI=F`, COMEX), platinum (`PL=F`, NYMEX),
   CL (`CL=F`, NYMEX). These are true futures series, not proxies; each snapshot
   stores the source label, contract name (e.g. "E-Mini S&P 500 Dec 26"), price,
   % change, and the source's market timestamp. Quotes appeared ~10 minutes
   behind wall-clock in smoke testing — treat as delayed, not real-time.
   Yahoo's endpoint is unofficial and can change or rate-limit; failures are
   recorded per-symbol in the `health` table, never fabricated over.
2. **Repo/workflow monitor** — every 15 min (enforced floor in code), checks
   `reppiks490/Icarus-engine`. Open PRs, open issues, and main commits are
   read through the GitHub connector CLI read tools
   (`/opt/hatch/bin/github call-read-tool`), always with the explicit
   `--account` from `github_account_id` in `config.json` — **reppiks490
   only**, per user instruction; no other linked account is ever used.
   Workflow runs have no connector tool, so that one leg still uses the
   unauthenticated GitHub REST API; it is **non-fatal**: on HTTP 403/429
   rate limit (the shared-egress-IP quota was exhausted 2026-12-10) the
   monitor keeps the last known failed runs, records a degraded detail
   with the reset/retry-after time, backs off REST calls until reset, and
   health stays fresh-but-degraded instead of going stale. A whole-monitor
   rate limit likewise leaves prior state untouched with degraded-fresh
   health. State is kept in SQLite; alerts are written to the `alerts`
   table **only on change** (new failed run — suppressed while workflow
   data is degraded — new PR/issue, new commits). First run records one
   initialization alert. Nothing messages the user directly; a scheduled
   agent check should read new alerts (see Recovery).
3. **Daily paper-profit monitor** — **no source found yet** (see below).
   Dashboard shows "No paper P&L source found yet." Config slot:
   `paper_profit.repo_path` in `config.json` — set it to a repo-relative
   CSV/JSON/JSONL file with a date column (`date`/`day`/`session_date`) and a
   profit column (`daily_profit`/`daily_pnl`/`profit`/`pnl`/`net_pnl`/
   `realized_pnl`) and the monitor will fetch it hourly from
   raw.githubusercontent.com and store daily rows. No numbers are ever invented.
4. **Dashboard + worker** — localhost-only web dashboard at
   `http://127.0.0.1:8765/` (`/health` and `/api/status` return JSON), plus a
   SQLite job queue. Enqueue a sample report job with
   `python3 app.py enqueue-report`; the worker writes `reports/report-<id>.md`.

## Paper-profit source search (2026-12-10)

Searched via GitHub API (no clone): root, `data/`, `research/` (incl.
`research/results/` backtest .txt outputs), `coordination/`, `docs/`,
`icarus_engine/`, `icarus/`, `config/`, `presets/`, `tools/`, `integration/`,
`icarus_bridge/`, plus top levels of `cl_lab/` and `automation_intelligence/`
(incl. `automation_intelligence/cl_lab/`, champions.json etc.), and
`ICARUS_STATE.md` / `HANDOFF.md` / `README.md` text. Filename search for
pnl/profit/paper/simulated/equity/daily/ledger/journal/trade/fill found no
daily paper P&L artifact. Code search API requires auth (401 unauthenticated),
and the full recursive tree truncates inside `automation_intelligence/`
(45k+ entries), so a deeply nested artifact there cannot be ruled out.
`HANDOFF.md` describes live *paper* trading as a local runner
(`python -m icarus_engine.cli run --port 8791`, dashboard on the owner's
machine) — consistent with results living locally, not committed.
`ICARUS_STATE.md` says no setup is proven and nothing is execution-authorized.

## Run / operate

```sh
cd ~/workspace/icarus-services
./scripts/start.sh     # background daemon, pid in state/daemon.pid
./scripts/status.sh    # process + dashboard health
./scripts/stop.sh
python3 app.py collect-once | monitor-once | profit-once | status
python3 app.py enqueue-report && python3 app.py worker-once
python3 -m unittest discover -s tests -v
```

State: `state/icarus_services.sqlite3` (snapshots, alerts, kv state, jobs,
profit_daily, health). Logs: `logs/daemon.log`. Config: `config.json`.

## Supervision & recovery — important limitation found in smoke test

`systemd/icarus-services.service` is written for the guest systemd
(`WantedBy=default.target`, absolute paths, `Restart=on-failure`,
`RestartSec=10`, start limits, `TimeoutStopSec=20`, `KillMode=control-group`).
It was installed, enabled, started, and restart-tested successfully — **but**
inside the systemd context the collector and repo monitor fail with
`SSL: WRONG_VERSION_NUMBER`: this runtime's egress goes through a credentialed
proxy supplied via environment variables to agent processes, which systemd
services do not inherit, and proxy credentials must not be copied into unit
files. The unit was therefore disabled and removed from `/etc/systemd/system/`
so it cannot grab the dashboard port on reboot with broken collectors; the
workspace copy remains ready if a supported credential path appears.

Current running mode: daemon launched via `scripts/start.sh` from an agent
context, inheriting the runtime proxy environment (not stored anywhere).
Verified working end-to-end in that mode.

**Recovery check the main agent should schedule** (cron, e.g. every 15–30 min
and after any VM replacement): run `scripts/status.sh`; if the process is
down, run `scripts/start.sh`, wait, re-check `/health`, and verify component
`last_ok` timestamps advance (collector ≤ ~2 min old, repo monitor ≤ ~20 min
old) before claiming health. Also read `alerts` rows newer than the last
reported id and relay only those. Do not start a second copy if one is
running (start.sh already guards via pid file; also check port 8765).

**Restart only helps a down daemon — not upstream rate limits.** If
`repo_monitor` health detail says `degraded: rate limited` (or workflow
runs degraded) with a *fresh* `last_ok`, the monitor is alive and backing
off correctly; restarting changes nothing and must not be looped. Wait for
the stated retry-after/reset time. Restart is warranted only when the
process is down, the dashboard does not answer, or `last_ok` is genuinely
stale with a non-rate-limit error.

## Limitations

- Yahoo chart API is unofficial/delayed; not suitable for execution decisions.
- Workflow-runs leg still uses the unauthenticated GitHub REST API (no
  connector tool for Actions runs); its rate limit is shared per egress IP.
  That leg degrades non-fatally with backoff (see component 2); PRs/issues/
  commits use the authenticated connector under reppiks490's account.
- Dashboard is localhost-only by design (code refuses non-127.0.0.1 binds);
  it is not reachable from the user's phone unless the main agent surfaces it.
- Single-process daemon: a crash stops all components until restart/recovery.
- Paper profit remains unmonitored until a real source path is configured.
