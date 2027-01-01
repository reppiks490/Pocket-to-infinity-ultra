# Meta-optimizer log

## 2026-12-11 (first weekly run, ~1 day of data)
Evidence: `meta-report-2026-12-11.json` (tools/meta_report.py, built this run).

- Ledger 100/750, 100 unique fingerprints. Lanes 10–11/75 except ml-signals
  5/75 — explained by its 16:03 CT daily slot not yet fired at run time
  (15:46 CT), not a dead lane. No metric receipt for ml-signals; burn receipt
  is aggregate-only; one mean-reversion receipt lacks metrics.
- Receipt yields (12 lane receipts): found 88, accepted 55, rejected 33,
  duplicates 2. Accept rate is a 5-per-run cap artifact — 62.5% in 6 lanes,
  breakout-orb 50%, microstructure 55.6%, statarb-pairs 100% (found only 5).
  Sample = 1–2 runs/lane. No lane expansion/starving is justified on this.
- Rejection drivers (29 notes, multi-label): duplicate/overlap 8,
  source-quality 8, near-variant 7, paywall/licensing 6, data 4, decayed 4.
  Cross-lane collision is the top cost; one duplicate source URL slipped
  through (TugOfWar.pdf in mean-reversion + seasonality-calendar, distinct
  fingerprints) — meta_report now flags duplicate source URLs.
- Verdicts (#334): pilot-001 0/5 ready for exact zero-cost validation
  (Pepe). dot's public-series manifest (DGS10, WTI spot usable as
  observation; VIXCLS link-only, copyright) changes no disposition.
  Legion ES month-turn calendar fixture passed 7/7, awaiting Pepe review.
  Next owners already triggered in #334 comment 7632823723.
- MFFU: issue #515 gates still 0/11 (unchanged since Dec 10), PR #641 open,
  #640/#642 merged. No gate movement; proof still needs Dà's PC. Astra untouched.

Decisions:
- No cadence/quota change: 10 lanes × 5/day = 50/day covers remaining 650 in
  ~13 days; discovery is not the bottleneck, validation/data is. Expanding
  lanes would grow the unvalidated queue. (Scheduler-body edits to other
  jobs are also outside this run's authority; recommendations logged here
  for the Friday digest / main agent.)
- Reallocate within runs, not across cadence: data-first screening before
  ledgering (per #334 compounding feedback); favor public-series-aligned
  candidates in seasonality-calendar/carry-macro/volatility; deprioritize
  intraday data-heavy microstructure/breakout-orb picks needing event-ordered
  fills; require cross-lane source-URL check (meta_report) before ledgering.
- Automation built: tools/meta_report.py replaces hand-aggregation of
  ledger+receipts (done manually 3+ times across digests/receipts); flags
  receipt gaps and duplicate source URLs.
- Revisit reallocation next week with ≥5 receipts/lane and first batch
  (~25/lane) verdicts; starve/expand only on verdict pass rate, not accept rate.

## 2026-12-18 (weekly run)
Evidence: `meta-report-2026-12-18.txt` (tools/meta_report.py); #334 read-only
(51 comments, last 2026-12-17T00:17Z, dot momentum-001 handoff); MFFU #515
read-only (updated 2026-12-12, no gate movement).

- Ledger 450/750 (60%), 450 unique fingerprints; lanes 45-46/75 except
  ml-signals 40/75 (later daily slot, not dead). 82 lane receipts: found 971,
  accepted 405, rejected 566, duplicates 58. Accept rate is still the
  5-per-run cap artifact (38.5% microstructure to 47.4% momentum), NOT
  validated yield — no candidate has a verdict pass rate yet.
- Rejection drivers (568 notes, multi-label): duplicate/overlap 105 +
  near-variant 33, data-availability 52, paywall/licensing 47,
  source-quality 24. Momentum has the highest duplicate count (11);
  seasonality-calendar most efficient (45.5% accept, 3 dup);
  microstructure weakest (38.5%, data-heavy). 14 source URLs ledgered 2-3x.
- Verdicts (#334): pilot-001 still 0/5 ready; revised intake convention
  (7747951522) still awaits Legion Foundry field review + Pepe deep review,
  then dot manifest re-check; dot confirmed 2026-12-17 no momentum-001
  manifest/PR exists. Foundry registrations remain 0. Registration, not
  discovery, is the bottleneck — expanding lanes grows the unvalidated queue.
- MFFU: #515 unchanged since 2026-12-12, gates not advanced, pin-or-integrate
  + Sim101 proof still pending. Astra untouched, no live arming.

Decisions:
- No cadence/quota/scheduler change warranted: 10 lanes x 5/day = 50/day
  covers remaining 300 in ~6 days; no lane is dead and none has validated
  yield to expand. Starving/expanding on cap-artifact accept rates would be
  noise-chasing. Revisit only after first batch verdicts (momentum-001).
- Reallocate within runs: momentum/mean-reversion/volatility/carry-macro
  (dup 8-11) must run cross-lane source-URL + adjacency check before
  ledgering; microstructure/breakout-orb favor public-data candidates over
  event-ordered-fill picks; seasonality-calendar pattern (calendar/public
  series) is the template for data-first screening.
- Automation built: intake_tools.py validate now warns on source_url
  already in ledger or repeated within batch, and errors on within-batch
  duplicate fingerprints (manual meta-report check repeated 3+ times;
  verified against a ledgered candidate: WARN + dup-fingerprint error).
- Blocker escalated for Friday digest: Legion + Pepe verdicts on revised
  convention are the critical path; every day without them, ~50 more
  unregistered candidates queue.

## 2026-12-25 (weekly run, Stage 1 day 1)
Evidence: `meta-report-2026-12-25.json` (tools/pace_metrics.py, built this
run); `condense/report-2026-12-25.md`; #334 read-only (54 comments, last
2026-12-24 takeover, no new Pepe/Legion/dot verdicts since dot's Dec 18
digest); MFFU #515 read-only (open, 0/11, updated 2026-12-12), PR #641
open/blocked since 2026-12-11. Astra untouched, no live arming.

Plain meaning: retail intake is running at Stage 1 pace and mostly
producing distinct candidates, but the first retail day is more
variant-heavy than the academic corpus, so pace holds — no speedup, no
throttle.

- Condense (repaired, see below): raw 828 = canonical 783 + variants 24
  (18 clustered + 6 intake-adjudicated distinct=false) + weeded 21.
  Canonical yield 94.6%, variant+weed 5.43% overall. Since the Dec 24
  baseline (727/691/15/21): raw +101, canonical +92, variants +9,
  weeded +0 — marginal variant+weed 8.9% (7.5-10% hold band), marginal
  canonical yield 91.1%. Rolling last-300 variant+weed 4.33% (13/300).
  Academic lanes complete 75/75 x10, all 10 retail lanes enabled
  (7-8 each, 78 total); registrations still 0, nothing evaluated.
- Lane variant rates: retail-ict-smc 5/8 variants (canonical 3/8),
  retail-trend-indicators 2/8, retail-swing-setups 1/8, other retail
  lanes 0. Academic tail: mean-reversion weed-heavy (11/75, mostly
  weak_source), momentum 7/75 variant+weed. No lane is dead; ict-smc
  is variant-saturated against the house sweep core on first evidence.
- Receipts: 7d duplicates/found 17.4% (161/924, academic tail:
  mean-reversion 38%, momentum 30%, microstructure 29%),
  found:accepted 2.65, accepted/run 5.21. Since baseline:
  duplicates/found 11.8%, found:accepted 2.22. Dec 25 retail:
  accepted/run ~7.7 at cap 8. No allowance/quota failure in receipts;
  runs attempted/failed is not metered in receipts (successes only),
  stated as a gap, not as proof of headroom.
- Source quality: D_low share of new 3/101 (3.0%) but 78/78 retail
  bodies are unscored practitioner_unreviewed, so the D_low metric is
  blind for retail. Data tier of new: 78/101 unavailable/needs-evidence
  (honest v2 state, not weeded), 11 licensed, 9 zero-cost.
- Verdicts: pilot-001 still 0/5; convention v2 Muse-led reviews stand;
  no verdict pass rate exists for intake candidates yet — canonical is
  a deduplicated queue, not validation.
- MFFU: no gate movement (1/14, #515 0/11, #641 blocked). Pin-or-
  integrate + Sim101 proof still pending outside this lane.

Decisions:
- HOLD Stage 1: retail cap 8/run, ~10 runs/day, max 2 subagents/run.
  Stage 2 not eligible (day 1/14, new raw 101/700, duplicates/found
  7d 17.4% > 15%). No auto-throttle (rolling variant+weed 4.33%,
  yield 94.6%). No cadence/quota/scheduler-body change; pace-state.json
  updated with metrics, decision, and lane rules below (lane bodies
  already defer to pace-state.json; body amendment deferred to the
  next stage edit to avoid 10 approval/burn-heavy edits on day-1
  evidence).
- Lane rules via pace-state.json `lane_rules_2026_12_25`:
  adjudicated variant_of candidates are NOT ledgered and do not count
  toward cap/quota (receipt adjudications only; existing 6
  distinct=false rows stay and condense excludes them); receipts only
  in run-receipts.jsonl, never receipt JSON in intake/<lane>/;
  source_quality must carry honest numeric score_10; ict-smc/trend on
  variant watch — another <50%-distinct run cuts that lane's cap or
  rolls its partition early.
- Automation built/repaired (manual steps repeated 3+ times):
  condense_pass.py crashed on retail era — receipt JSON in intake
  dirs, v2 bodies without metadata.lane, ledger fingerprint =
  rfp-v2 (8 collision groups/17 rows, adjudicated distinct), and
  clustering missing all 6 intake-adjudicated variants. Fixed:
  skip non-candidate JSON, lane from directory, ledger matching by
  file/legacy-fp/rfp-v2, distinct=false counted variant not
  canonical, unscored declared tiers surfaced, unledgered bodies
  flagged/excluded. Reconciles 828 = 783 + 24 + 21.
  tools/pace_metrics.py now computes the weekly pace metrics +
  Stage 2 trigger check from ledger/receipts/condense.
- Next: recheck marginal variant+weed and ict-smc distinct rate next
  week; Stage 2 earliest ~2027-01-07 if triggers pass; spend stays on
  registration/operators/data over raw volume while registrations=0.
