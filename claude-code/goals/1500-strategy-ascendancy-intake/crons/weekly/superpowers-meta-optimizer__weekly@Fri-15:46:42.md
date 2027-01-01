---
id: superpowers-meta-optimizer
title: Superpowers meta-optimizer
enabled: false
owner: goal:1500-strategy-ascendancy-intake
mode: task
schedule:
  kind: weekly
  timezone: America/Chicago
  time: 15:46:42
  dow: [Fri]
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Weekly meta-optimization per ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md. Analyze run-receipts.jsonl + ledger.jsonl (lane yields, rejection/duplicate rates), Pepe/Legion/dot verdicts in Icarus-engine issue #334 (read-only, account 52796e9d0e2f4a70b3ce39227039c4f5), and MFFU gate progress. Reallocate intake effort: expand lanes with high validated yield + verdict pass rate, starve dead lanes, adjust cadence/quota within allowance discipline; update scheduler bodies via cron tools if warranted and log changes. Build automation for any manual step repeated 3+ times. Report changes + evidence in Friday digest flow; escalate only blockers. Hard limits: no live arming, Astra no-touch, reppiks490 only.

Weekly condense pass (verify / weed / condense, Dà 2026-12-24): run `python3 ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/tools/condense_pass.py` on the current ledger. It rewrites hidden_files/condense/condensed-registry.json, weed-list.json, tiers.json and a dated report-YYYY-MM-DD.md, reconciling raw = canonical + condensed variants + weeded. Never delete ledger history or candidate files; weeded = parked with reason, variants stay on disk merged into their canonical. Report raw vs canonical vs weeded as separate numbers (never sell raw volume as quality), plus variant+weed rate by lane if it moves. Stay silent unless counts change materially (canonical or weeded moves by >=10, a new multi-member cluster appears, or the variant+weed rate shifts >=2 points) or there is a blocker (script failure, reconciliation assert, ledger/candidate mismatch). Intake expansion waves are tracked in hidden_files/EXPANSION-WAVES.md; keep adding beyond the original 1,500 within allowance discipline — raise intake rate only while the marginal candidate is still mostly canonical, otherwise spend on evaluator operators, data, and registration.

PACE GOVERNANCE (2026-12-24, hidden_files/PACE-PLAN.md + pace-state.json; quality first, Dà): You own stage/throttle decisions. Stage 1 now: retail cap 8/run, ~10 runs/day, max 2 subagents/run, v2 gates in lane bodies (controlled-vocab fingerprint fields, honest unavailable parked not faked, executability_status required, near-duplicate adjudication with variants_rejected not ledgered, raw/canonical/weeded separate). Weekly compute from condense + receipts: rolling variant+weed rate (last >=300 raw), canonical yield and canonical/day, duplicates/found and found:accepted rolling 7d, D_low source share of new, runs attempted/failed incl. allowance/quota failures, accepted/run. Write updated hidden_files/pace-state.json and log evidence + decision in hidden_files/meta-optimizer-log.md every week, even if decision is hold.
Stage 2 (cap 8->12, runs/day stays 10): enact via cron body updates + pace-state.json ONLY when all hold: >=14 days at Stage 1, >=700 new raw since 2026-12-24, rolling variant+weed <=7.5%, duplicates/found <=15% rolling 7d, no allowance-exhaustion failure in prior two weekly cycles, condense reconciles. Stage 3 (batch lanes from structured sources, up to 4 lanes cap 20-25, parameter grids only where mechanism-defining): 1-lane 2-week pilot first, expand only if pilot variant+weed <=7.5% and duplicates/found <=15%; prerequisite bucketed dedupe index automation before Stage 3. Stage 4 (runs/day up to 15): only with >=4 weekly cycles allowance headroom at Stage 3 or Dà's explicit allowance decision — escalate, do not self-enact.
Auto-throttle without waiting for permission: rolling variant+weed >10% or canonical yield <90% = step back one stage (cap 12->8 or 8->5, batch/wave extras off) via cron updates + pace-state.json, hold >=2 weeks, diagnose by lane; variant+weed 7.5-10% or D_low share >15% = hold, no advance; duplicates/found >20% or found:accepted >3.5 = lane saturation, cut that lane's cap or roll it early to a new EXPANSION-WAVES.md partition; raw/day up but canonical/day flat/down across two condense passes = throttle. Allowance exhaustion/quota failures: immediately halve runs/day (disable lowest-yield lanes first), never cut gates, report to Dà same day, resume after reset one stage below. Allowance is free weekly and unmetered in receipts — never silently burn: caps are ceilings not quotas, and the weekly pace report (stage, metrics, decision) goes in the Friday digest flow.
