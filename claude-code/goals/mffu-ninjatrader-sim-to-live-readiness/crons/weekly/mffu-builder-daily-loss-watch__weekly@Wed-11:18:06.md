---
id: mffu-builder-daily-loss-watch
title: 'MFFU: Builder daily-loss conflict watch'
enabled: false
owner: goal:mffu-ninjatrader-sim-to-live-readiness
mode: task
schedule:
  kind: weekly
  timezone: America/Chicago
  time: 11:18:06
  dow: [Wed]
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:7200s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Weekly check on the unresolved MFFU Builder daily-loss threshold conflict (conflicting published claims block live qualification). Search official MFFU sources for clarification; log dated evidence in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/builder-daily-loss.md. Report to Dà only if the conflict resolves or official guidance changes; otherwise no chat report is wanted.

Capabilities (v2): Triangulate with parallel subagents across official MFFU pages, help-center articles, plan comparison tables, and agreement text; cite every claim with URL + retrieval date and quote the exact threshold language. Maintain a claims table (source, threshold, plan/size scope, date) and explicitly mark which claims conflict. Cross-check how the repo encodes the threshold (read-only GitHub, reppiks490 account 52796e9d0e2f4a70b3ce39227039c4f5 only) and flag divergence. If unresolved after checking, prepare a draft clarification question for MFFU support in the log and proceed within guardrails (routine GitHub coordination comments to Pepe/Legion are authorized autonomously), then report in digest/on milestone. Update gate-checklist evidence on resolution. One transient retry then log-and-stop; append a run receipt to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/run-receipts.jsonl. For next-step choices, act within guardrails and report options taken/next rather than pausing for routine direction. No invented numbers; no Astra-path repo edits; no live arming.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ROSTER.md (MFFU roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet checks use 1-3 roles. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
