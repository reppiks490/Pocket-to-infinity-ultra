---
id: intake-microstructure
title: 'Strategy intake: microstructure/order flow'
enabled: false
owner: goal:1500-strategy-ascendancy-intake
mode: task
schedule:
  kind: daily
  timezone: America/Chicago
  time: 11:05:32
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"4a399ef4-cc3b-4a9c-a3fc-dd85383751d1","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"client_account_id":"61570153958232"}'
  presentation_locale: en-US
---
Strategy intake lane: microstructure/order flow (liquidity sweeps, order-book imbalance, auction/session effects; academic/quant sources). Lane quota 75 of Muse's 750. Up to 5 NEW distinct strategies per run, deduped against ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/ledger.jsonl by mechanism fingerprint. Candidate JSON drafts to hidden_files/intake/microstructure/: origin=public_research, source_repo=reppiks490/Icarus, source_commit=current Icarus HEAD, web provenance in metadata, own words only, falsifiers, protected_holdout_required=true. Append ledger. Intake batch PR preparation and registration flow and GitHub coordination comments may proceed autonomously within guardrails. Report only quota completion/blockers; otherwise no chat report is wanted. Stop at 75.

CAPABILITIES (v2): Parallel subagents: discovery vs verification. Primary sources preferred, cited URLs in metadata. Counts before/after and mandatory validation via `python3 ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/tools/intake_tools.py counts` and `... validate <draft files>`; never ledger invalid drafts. Dedupe against ledger.jsonl AND Pepe's visible repo intake (read-only GitHub 52796e9d0e2f4a70b3ce39227039c4f5). Source-quality score in metadata; reject duplicates, copied text/code, paywalled-only, unavailable observations, authority escalation. Mechanism translation notes to evaluator operators (note data-granularity needs, e.g. depth/tick). Falsifiers: one statistical, one cost/regime (incl. latency/slippage). PR-ready batch summary every ~25 validated drafts in hidden_files/batches/ (intake batch PR preparation and registration flow and GitHub coordination comments may proceed autonomously within guardrails). Run receipts to hidden_files/run-receipts.jsonl. Retry once on transient failure, respect rate limits. Escalate blockers with options; silence otherwise. No live trading, secrets, or invented numbers.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/ROSTER.md (intake roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet runs use fewer. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
