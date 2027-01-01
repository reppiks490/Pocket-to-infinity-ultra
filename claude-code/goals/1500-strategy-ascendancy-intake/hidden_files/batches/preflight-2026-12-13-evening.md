# Batch preflight — 2026-12-13 evening (for 2026-12-14 crossings)

Intake: 205/750. Lanes at 21: momentum, mean-reversion, volatility,
breakout-orb, seasonality-calendar. Lanes at 20: carry-macro,
microstructure, options-structures, statarb-pairs, ml-signals.

Audit tonight: all 200 candidate files in intake/* validate clean with
intake_tools.validate (schema, falsifiers, protected holdout, budgets,
no authority fields, public_research provenance); 200 unique
fingerprints, each in ledger exactly once; no duplicate titles; lane
metadata matches folder for every file. Ledger 205 = 200 files + 5
pilot-001 candidates (one each in the five 21-lanes).

Tomorrow every lane crosses ~25 if it accepts 5 (21+5=26, 20+5=25):
momentum 07:25, mean-reversion 07:53, volatility 09:12, carry-macro
10:39, microstructure 11:05, breakout-orb 12:25, options 13:16,
seasonality 13:49, statarb 15:10, ml-signals 16:03 CT.

Sequencing: prove the batch-PR/registration path once on momentum
(first crossing) before the other nine lane runs each prepare their
own batch the same day; reuse whatever path/branch convention works.
Foundry registrations still 0; pilot-001 still 0/5 ready.
