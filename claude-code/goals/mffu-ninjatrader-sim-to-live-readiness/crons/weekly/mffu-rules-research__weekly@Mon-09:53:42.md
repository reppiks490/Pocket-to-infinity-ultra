---
id: mffu-rules-research
title: 'MFFU: rules research'
enabled: false
owner: goal:mffu-ninjatrader-sim-to-live-readiness
mode: task
schedule:
  kind: weekly
  timezone: America/Chicago
  time: 09:53:42
  dow: [Mon]
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:7200s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Weekly research on current MyFundedFutures (MFFU) rules from primary sources (official MFFU site/help center): plan variants, trailing drawdown, daily loss, session/news restrictions, allowed products, automation/API policy. Append dated findings with source URLs to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/mffu-rules-log.md. Report to Dà only material rule changes or newly resolved ambiguities; otherwise no chat report is wanted. Do not edit any repo files.

Capabilities (v2): Use parallel subagents for independent research legs (plan variants, drawdown/loss rules, automation policy), each citing primary-source URLs with retrieval dates; score source quality (official help center/agreement > support replies > third-party summaries) and flag conflicts between sources instead of picking one silently. Diff findings against the previous log entry and against propfirm-rules assumptions visible in the repo (read-only, GitHub pinned to reppiks490 account 52796e9d0e2f4a70b3ce39227039c4f5, never cheeks102); note where repo assumptions diverge from current published rules. Update gate-checklist evidence when a rule ambiguity resolves. One transient retry then log-and-stop; append a run receipt to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/run-receipts.jsonl. When a rule change affects next steps, proceed within guardrails and report with options taken/next. No invented numbers; Astra-path edits remain no-touch and routine GitHub coordination comments to Pepe/Legion are authorized autonomously; no live arming.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ROSTER.md (MFFU roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet checks use 1-3 roles. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
