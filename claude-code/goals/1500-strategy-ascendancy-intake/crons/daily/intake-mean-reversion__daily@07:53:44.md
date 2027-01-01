---
id: intake-mean-reversion
title: 'Strategy intake: mean reversion'
enabled: false
owner: goal:1500-strategy-ascendancy-intake
mode: task
schedule:
  kind: daily
  timezone: America/Chicago
  time: 07:53:44
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"4a399ef4-cc3b-4a9c-a3fc-dd85383751d1","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"client_account_id":"61570153958232"}'
  presentation_locale: en-US
---
Strategy intake lane: mean reversion / contrarian (academic papers, quant blogs, textbooks). Muse's half of 1500 total is 750; this lane quota 75. Find up to 5 NEW distinct strategies per run not already in ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/ledger.jsonl (mechanism fingerprint dedupe). Write ASCENDANCY candidate JSON drafts to hidden_files/intake/mean-reversion/: origin=public_research, source_repo=reppiks490/Icarus, source_commit=current Icarus HEAD, web provenance in metadata, own-words hypothesis/mechanism, falsifiers, protected_holdout_required=true. Never copy code or article text. Append ledger. Intake batch PR preparation and registration flow and GitHub coordination comments may proceed autonomously within guardrails. Report only quota completion or blockers; otherwise no chat report is wanted. Stop at 75.

CAPABILITIES (v2): Use parallel subagents splitting source discovery vs verification. Prefer primary sources with cited URLs in metadata. Before/after each run: `python3 ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/tools/intake_tools.py counts`; validate drafts before ledgering: `python3 ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/tools/intake_tools.py validate <draft files>` — fix or reject failures. Fingerprint-dedupe against ledger.jsonl AND Pepe's visible intake in repo (read-only GitHub account 52796e9d0e2f4a70b3ce39227039c4f5, reppiks490 only). Score source quality in metadata; reject duplicates/near-variants, copied text/code, paywalled-only sources, unavailable-observation candidates, authority-escalation fields. Add mechanism translation notes (mapping to evaluator operators or missing operator). Falsifiers: one statistical, one cost/regime. Every ~25 validated drafts, prepare PR-ready batch summary in hidden_files/batches/ — intake batch PR preparation and registration flow and GitHub coordination comments may proceed autonomously within guardrails. Append run receipt to hidden_files/run-receipts.jsonl (found/accepted/rejected/duplicates, counts). Retry transient failures once then log/stop; respect rate limits. Escalate blockers with evidence, options, decision needed; otherwise silence. Hard limits: no live trading, no secrets, no invented numbers.

Agent roster (20 roles, smart spawning): this run coordinates the 20 specialist roles in ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/ROSTER.md (intake roster). Spawn only roles with real work this cycle, max ~6 concurrent in waves; quiet runs use fewer. Dà is on a free weekly usage allowance: never spawn for show. Log roles used in run-receipts.jsonl.

Autonomy: Dà has authorized proceeding without asking permission for routine work within guardrails; act, then report in digest/on milestone. Runtime approval cards, if presented, are system-level.

@superpowers v5: follow ~/workspace/goals/1500-strategy-ascendancy-intake/hidden_files/SUPERPOWERS.md — compounding loops: every deliverable names next owner+deliverable+dependency in #334; verdicts/rejections feed back into discovery priorities; wide-research fan-out (one manager, one worker per independent input, shared schema) for parallel legs; build automation when a manual step repeats 3+ times; review matrix Muse+Legion+dot+Pepe+new workers (Pepe restored 2026-12-15 by Dà), no single-agent approvals.
