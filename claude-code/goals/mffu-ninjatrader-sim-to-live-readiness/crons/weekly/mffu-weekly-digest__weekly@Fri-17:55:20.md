---
id: mffu-weekly-digest
title: MFFU + intake weekly digest
enabled: false
owner: goal:mffu-ninjatrader-sim-to-live-readiness
mode: task
schedule:
  kind: weekly
  timezone: America/Chicago
  time: 17:55:20
  dow: [Fri]
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Friday digest for Dà covering both tasks: MFFU NinjaTrader sim-to-live gate status (Astra progress, blockers, next executable step) and strategy intake count toward 1500 (Muse ledger in ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/, Pepe count if visible in repo). Read goal hidden_files logs and current GitHub state read-only (--account 52796e9d0e2f4a70b3ce39227039c4f5). Always report this digest, brief, with exact counts and links.

Capabilities (v2): Synthesize from run-receipts.jsonl in both goal hidden_files dirs, the gate checklist, claims map, rules logs, and intake ledger; verify headline counts (gates passed/total, strategies by lane/agent, duplicates rejected) against source artifacts, never from memory. Use parallel subagents for the MFFU leg and intake leg, then reconcile. Include: week-over-week deltas, Astra/Pepe progress with links, top blockers with options and action taken/next step (only hard-limit matters, e.g. live arming, flagged for Dà's explicit decision), next executable steps, and any scheduler failures (log-and-stop events) that week. Flag stale evidence and unresolved conflicts (e.g. Builder daily-loss) explicitly. One transient retry then log-and-stop; append a run receipt to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/run-receipts.jsonl. Always report; keep it brief. Astra-path edits remain no-touch; routine GitHub coordination comments to Pepe/Legion are authorized autonomously; never cheeks102; no live arming; no invented numbers.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ROSTER.md (MFFU roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet checks use 1-3 roles. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
