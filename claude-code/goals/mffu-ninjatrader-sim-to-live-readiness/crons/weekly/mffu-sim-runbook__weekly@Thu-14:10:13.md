---
id: mffu-sim-runbook
title: 'MFFU: sim test runbook'
enabled: false
owner: goal:mffu-ninjatrader-sim-to-live-readiness
mode: task
schedule:
  kind: weekly
  timezone: America/Chicago
  time: 14:10:13
  dow: [Thu]
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:7200s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Maintain the owner-device MFFU sim test runbook at ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/files/sim-test-runbook.md: install exact AddOn bytes, NinjaTrader compile, Simulation account pairing, lifecycle proof (submit/cancel/change/flatten, protective orders, partial fills, disconnect/restart, duplicates). Read current repo state read-only via /opt/hatch/bin/github --account 52796e9d0e2f4a70b3ce39227039c4f5. Never edit Astra's repo paths. Report only when a runbook step becomes executable or blocked; otherwise no chat report is wanted.

Capabilities (v2): Keep the runbook executable-grade: exact prerequisites, byte/hash verification steps, expected evidence per step (screenshots, journal rows, readback receipts), and rollback/abort criteria. Add tabletop failure drills (disconnect mid-order, duplicate retry, partial fill, stale account snapshot, wrong-account binding, restart with open position) with expected fail-closed behavior and pass/fail checks. Cross-check runbook steps against current PR #640/#515 state, owner-actions claims, and Astra's footprint before marking any step executable; use parallel subagents to verify repo state vs MFFU/NinjaTrader primary-source docs (cited URLs). Update gate-checklist evidence when a step's status changes. One transient retry then log-and-stop; append a run receipt to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/run-receipts.jsonl. Report with options when Dà's device action is needed (physical owner-device step, not routine direction). Astra-path edits remain no-touch; routine GitHub coordination comments to Pepe/Legion are authorized autonomously; never cheeks102; no live arming; no secrets in the runbook.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ROSTER.md (MFFU roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet checks use 1-3 roles. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
