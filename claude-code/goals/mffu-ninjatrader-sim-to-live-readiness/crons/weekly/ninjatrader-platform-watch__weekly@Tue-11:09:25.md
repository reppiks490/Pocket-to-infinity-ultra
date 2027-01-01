---
id: ninjatrader-platform-watch
title: NinjaTrader platform watch
enabled: false
owner: goal:mffu-ninjatrader-sim-to-live-readiness
mode: task
schedule:
  kind: weekly
  timezone: America/Chicago
  time: 11:09:25
  dow: [Tue]
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:7200s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Weekly check of NinjaTrader platform changes relevant to the Icarus MFFU AddOn: release notes, AddOn/NinjaScript API changes, connection or account-policy changes. Log dated notes in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ninjatrader-watch.md. Report only changes that could break the AddOn or affect sim/live trading; otherwise no chat report is wanted. No Astra-path repo edits (Astra lane); routine GitHub coordination comments to Pepe/Legion are authorized autonomously.

Capabilities (v2): Research primary sources (NinjaTrader release notes, help guides, forum announcements from staff) with cited URLs and dates; use parallel subagents for release notes vs API/account-policy legs. Map each relevant change to the AddOn surface it could affect (compile, OrderUpdate/ExecutionUpdate callbacks, connection handling, account binding) by reading the repo read-only (GitHub pinned to reppiks490 account 52796e9d0e2f4a70b3ce39227039c4f5, never cheeks102) — analysis only, never edits to Astra's paths. Note required re-verification steps for the sim runbook when a breaking change lands. One transient retry then log-and-stop; append a run receipt to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/run-receipts.jsonl. If a change blocks sim proof, act within guardrails where possible, then report with evidence and options taken/next. No live arming; no secrets in logs.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ROSTER.md (MFFU roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet checks use 1-3 roles. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
