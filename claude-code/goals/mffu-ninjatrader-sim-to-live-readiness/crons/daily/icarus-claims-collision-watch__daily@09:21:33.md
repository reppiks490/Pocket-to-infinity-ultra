---
id: icarus-claims-collision-watch
title: Icarus claims / collision watch
enabled: false
owner: goal:mffu-ninjatrader-sim-to-live-readiness
mode: task
schedule:
  kind: daily
  timezone: America/Chicago
  time: 09:21:33
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Daily read-only check of reppiks490/icarus-owner-actions claims (PLAN/CLAIM PRs/issues) via /opt/hatch/bin/github --account 52796e9d0e2f4a70b3ce39227039c4f5, watermark in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/claims-watermark.txt. Flag any claim overlapping Muse/Pepe lanes (MFFU monitor/research, strategy intake) or Astra handoffs. Report only overlaps/handoffs; otherwise no chat report is wanted.

Capabilities (v2): Build/maintain a claim map in hidden_files/claims-map.md (claimant, paths/repos, expiry/state, evidence links) so overlaps are computed, not eyeballed; inspect claim PR diffs to extract exact claimed paths. Cross-check against Astra's active footprint (PR #640, draft stack), Pepe's visible PRs/ledger, and Muse's lanes before any shared write is contemplated. Use parallel subagents when multiple new claims appear. Detect stale/expired claims and silent scope expansions. Idempotent watermark; one transient retry then log-and-stop. Append a run receipt to ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/run-receipts.jsonl. For overlaps, act within guardrails (yield or split lanes; routine GitHub coordination comments to Pepe/Legion are authorized autonomously) and report exact evidence and options taken/next. Astra-path edits remain no-touch; never cheeks102; no live arming.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/mffu-ninjatrader-sim-to-live-readiness/hidden_files/ROSTER.md (MFFU roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet checks use 1-3 roles. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
