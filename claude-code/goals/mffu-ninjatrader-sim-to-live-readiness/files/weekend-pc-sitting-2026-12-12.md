# Weekend PC sitting — updated 2026-12-12 (Sat) morning CT

Supersedes the MFFU half of the 2026-12-11 evening plan. The profit-export
half is unchanged.

## 1. MFFU Sim101 proof — HOLD the install until the target is pinned

Why: after the evening plan was sent, issue #515 got a new "Combined MFFU
source qualification checkpoint" (comment 7644158881, 2026-12-12T04:13Z).
The combined candidate is a **local-only** immutable tree
`d7b2827fd9de7225141b3c27ba99cd5dc24401ce` (base/head
`e5696f3135a2e402c198c67c54eeb055b80123d9` + 15 frozen paths) — no commit,
push, merge, or deployment, and explicitly not remotely reproducible.
Installed AddOn is older and the helper is absent; the actual MFFU-issued
NinjaTrader connection is still untested; dispatch/execution authorization
remain false; issue #515 gates remain 0/11.

Installing the previously named landed-main AddOn (blob `9cddfd0c...`) now
risks proving bytes that are already superseded — the same stale-evidence
trap as the intermediate `a6f3f560...` build.

Before the PC install, one of these must land:
- [ ] Integrated remote commit of the combined candidate + exact-head CI, or
- [ ] An explicit decision recorded in #515/#334 that `9cddfd0c...` (landed
      main) is the release candidate to install and prove.

Then, on the PC (dispatch stays disabled, nothing live armed):
- [ ] Install exact pinned AddOn + helper bytes; record installed hashes
- [ ] Native NinjaScript Editor compile/load in installed NinjaTrader
- [ ] Fresh Sim101 / MFFU practice-session telemetry, lifecycle, callback,
      and reconciliation readback
- [ ] Post receipts to #515; Muse logs them against the gates and triggers
      Pepe's review in #334

## 2. Paper-profit export — still go (~15 min)

Unchanged; full steps in `workspace/icarus-services/exporter/README-EXPORT.md`:
- [ ] Create **private** repo `icarus-profit-export` under reppiks490
      (never a public repo — profit data)
- [ ] Clone on laptop; one initial commit; confirm `git push` works by hand
- [ ] Change engine token first if it still uses the public hard-coded
      default; set user env vars `ICARUS_EXPORT_TOKEN` (viewer token) and
      `ICARUS_EXPORT_REPO_DIR`; open a fresh PowerShell
- [ ] `python .\export_daily_profit.py --dry-run` — real numbers, no FAIL
- [ ] `python .\export_daily_profit.py --push` — verify `latest.json` in the
      private repo
- [ ] Schedule: `register-task.ps1`, then start the task once
      (daily 17:00 local + at logon)
- [ ] Tell Muse; Muse verifies the export lands and points the monitor at it
