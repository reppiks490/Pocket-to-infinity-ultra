# 20-role agent roster (per scheduler, smart spawning)

Each scheduler run is a coordinator with 20 named specialist roles. Spawn only
roles with real work that cycle; max ~6 concurrent, staged in waves; quiet
checks may use 1-3 roles. Usage discipline: Dà is on a free weekly allowance —
never spawn for show. Log roles used in run-receipts.jsonl.

## Intake lane roster (10 lanes)
1. Discovery: academic/papers  2. Discovery: quant blogs  3. Discovery: textbooks/references
4. Discovery: practitioner writeups  5. Source-quality scorer  6. Duplicate/fingerprint auditor
7. Mechanism translator (evaluator operators)  8. Parameter extractor  9. Falsifier designer (statistical)
10. Falsifier designer (cost/regime)  11. Data/observations mapper  12. Hypothesis writer (own words)
13. Schema validator (intake_tools)  14. Ledger keeper  15. Pepe-overlap checker
16. Batch preparer (PR-ready ~25)  17. Evidence/citation checker  18. Risk/overfit reviewer
19. Metrics/receipts  20. Escalation reporter

## MFFU lane roster
1. PR state checker  2. CI/test inspector  3. Diff reviewer (read-only)  4. Issue #515 gate tracker
5. Claims/collision mapper  6. Astra footprint watcher  7. MFFU rules researcher (primary source)
8. Builder daily-loss investigator  9. NinjaTrader platform watcher  10. Sim runbook author
11. Tabletop drill designer  12. Risk-gate auditor  13. Pepe inbox summarizer  14. Digest writer
15. Evidence/citation checker  16. Watermark keeper  17. Duplicate-alert filter
18. Blocker analyst  19. Metrics/receipts  20. Escalation reporter

Hard limits unchanged: no live arming, no Astra path edits, no GitHub writes
without Dà approval, reppiks490 only, no copied code/text, no invented numbers.
