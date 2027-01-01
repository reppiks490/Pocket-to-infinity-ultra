# Pace scaling plan — quality first, materially faster (2026-12-24)

Plain meaning: at the old pace the invisible 50,000 target takes about
1,000 days, which Dà rejected. This plan roughly triples the pace to a
steady ~150 raw/day (~142 canonical/day at observed yield) by raising
the per-run cap and switching some lanes to batch generation from
structured sources — not by adding many more daily runs, and not by
lowering the bar. Every stage advance is gated on the condense pass
proving the marginal candidate is still mostly canonical. If quality
slips, the plan throttles back automatically; a faster pace that buys
variants is failure (Dà, 2026-12-24).

Internal only: the 50,000 figure is the invisible, surpassable target.
It is not announced in #334 or as a quota in scheduler bodies; lane
bodies carry caps, gates, and throttle rules, not the number.

## Baseline evidence (2026-12-24 condense pass + run receipts)

- Raw 727 = canonical 691 + condensed variants 15 + weeded 21.
  Canonical yield 95.0%; variant+weed rate 5.0% (36/727).
- Receipts: exactly 50 accepted/day sustained 2026-12-12…23
  (10 runs/day × up to 5/run). Found 1,767 / accepted 722 /
  rejected 1,085 / duplicates 207 over the receipt history:
  found:accepted ≈ 2.45, duplicates/found ≈ 11.7%. Screening is
  working and there is a found-pool above the cap — the cap, not
  discovery, is the current binding constraint.
- Source quality: D_low_score 60/722 ≈ 8.3% of bodies. Data:
  licensed 478, zero-cost 215, unavailable/proprietary 29.
- Condense pass is cheap and scales (bucket-first blocking:
  4,850 pairs scored of 248,865 possible). Verification is not the
  bottleneck; evaluator operators, licensed data, and allowance are.

## Chosen pace and projections

Caps below are ceilings, not quotas: a run accepts only candidates
passing the v2 gates, even if that is below cap. Projections use
effective accepted/day, starting from raw 727 / canonical 691.

Ramp: Stage 1 ~80/day (65/day for the first day or so while the last
academic lanes finish at cap 5 and queued retail swaps in), Stage 2
~120/day from about day 15, Stage 3 steady ~150/day from about
day 45. Stage 4 (~200/day) is upside only, gated on allowance proof.

Days from 2026-12-24 to reach each total (ramp vs 50/day baseline):

| target | ramp raw | ramp canonical @95% | ramp canonical @90% | 50/day raw | 50/day canonical @95% | 50/day canonical @90% |
|---|---|---|---|---|---|---|
| 1,500 | ~10 | ~11 | ~12 | 16 | 18 | 19 |
| 10,000 | ~75 | ~78 | ~82 | 186 | 196 | 208 |
| 50,000 | ~342 | ~359 | ~379 | 986 | 1,039 | 1,097 |

So canonical 50,000 lands in roughly one year instead of roughly
three, and even if yield degrades to 90% it stays ~379 days. If
Stage 4 (200/day) proves affordable, canonical 50k @95% is ~260 days
at that steady pace. These are conditional projections: they assume
stage triggers keep passing and the free weekly allowance sustains
the run count (see Allowance). They are not a promise to burn.

Why this lever order: a run has large fixed cost (context load,
ledger dedupe scan, source search, subagent spawns) and smaller
marginal cost per extra accepted candidate from the same research
pass. Raising the per-run cap and batching from structured sources
amortizes the fixed cost; adding runs/day multiplies it. Runs/day
therefore stays at 10 through Stage 3.

## Quality gates v2 (Stage 1, in lane bodies now)

Convention v2 (`CONVENTION-V2.md`, Leg F 2026-12-24) governs candidate
body format; this plan governs pace only. All 10 retail lane bodies
(5 enabled + 5 queued) carry these gates verbatim in substance:

1. Structured fingerprint rfp-v2. `mechanism.structured_core` with
   exactly the 8 controlled-vocabulary fields
   (`structured-core-vocab-v1`: signal_operator, universe, formation,
   holding, weighting, direction, market, timeframe), no free text.
   Legacy `family`/`entry_rule_type` fields are descriptive, never the
   fingerprint. Coarse buckets so RSI-14 vs RSI-15 collide as variants.
   `unclassified_declared` only when no truthful value exists, and it
   forces adjudication (preflight rejects without it).
2. Honest `unavailable`/`needs_evidence` is a valid, registrable state:
   ledger it needs-evidence (`evidence_class=unavailable` +
   `details.status=needs_evidence` + `data_manifest_ref` naming dataset,
   coverage, fields, access terms). Never park/weed for unavailability,
   never relabel unobtainable data observed/derived. Observed
   licensed/point-in-time claims require a `data_manifest_ref`.
3. `mechanism.executability_status` (in mechanism, hashed — never in
   metadata): `executable_now` (requirements ⊆ {weighted_sum}) |
   `needs_operator:<name>` | `needs_precomputed_panel:<name>`, with the
   named operator/panel present in `mechanism.operator_requirements`.
   No silent approximation. Undefined entry/exit = reject/weed, never
   canonical. Every body also stamps
   `mechanism.holdout_status=undeclared_not_evaluable` and
   `mechanism.family_id=ascendancy-intake-programme-v1`;
   `source_commit` is the pinned intake commit (pin, not provenance,
   not current HEAD); volatile metadata (retrieved_at, lane, batch,
   ingested_by, overlap notes) goes to manifest sidecar/receipt only.
4. Adjudication net. rfp-v2 collision, shared `source_url`, or
   title-token Jaccard ≥ 0.40 vs ledger/batch, or any
   `unclassified_declared` field, requires recorded adjudication
   (`distinct_because`|`variant_of`; both entries in-batch) before
   ledgering as distinct. Parameter/filter/threshold-only differences
   are variants of their canonical, counted as variants, not new
   distinct. Distinct requires different signal input, economic
   mechanism, market structure, or horizon/regime class. Every draft
   passes `tools/convention_v2.py validate` with errors=0 before
   ledgering.
5. Raw / distinct / variants / needs-evidence / weeded reported
   separately, always. Receipts carry stage, cap, found, raw_accepted,
   distinct, variants_recorded, needs_evidence, weeded, duplicates,
   adjudications, counts before/after. Raw volume is never presented
   as the canonical set or as quality.

## Stages, triggers, throttles

### Stage 1 — now (implemented 2026-12-24)
- v2 gates into all 10 retail lane bodies (5 enabled + 5 queued, so
  swap-ins inherit them) and pace governance into the meta-optimizer.
- Per-run cap 5 → 8 on retail lanes only. Academic lanes finishing
  today are untouched (cap 5, schedules unchanged). Runs/day stays
  ~10; queued retail still swaps 1-for-1 as academic lanes complete
  (enabling queued early would gain only a few candidates before the
  swap happens anyway, at a 15-run/day allowance spike — not worth
  it). Effective pace ~65/day transient, ~80/day steady.
- Allowance funding: max 2 subagents per intake run (one discovery,
  one adversarial checker); remaining roster roles are done inline
  or by script (intake_tools/condense), not by spawning. Receipts
  have been logging ~11 roles/run; role count is a burn driver.
- `hidden_files/pace-state.json` is the machine-readable stage/cap
  state lanes read at run start; meta-optimizer owns updating it.

### Stage 2 — cap 8 → 12, runs/day still 10 (~120/day effective)
Enter only when ALL hold, checked by meta-optimizer from condense +
receipts: ≥14 days at Stage 1 and ≥700 new raw since 2026-12-24;
rolling variant+weed rate ≤7.5% over the last ≥300 raw (condense);
duplicates/found ≤15% rolling 7 days; no allowance-exhaustion
failure in the prior two weekly cycles; condense reconciles
(raw = canonical + variants + weeded).
Implementation then: meta-optimizer raises cap in lane bodies +
pace-state.json and logs evidence. No new runs/day.

### Stage 3 — batch generation from structured sources (~150/day)
Convert up to 4 of the 10 lanes to batch lanes (cap 20–25/run);
other lanes cap 8–10. Batch sources are enumerations where one
research pass yields many distinct falsifiable candidates:
published factor libraries (each factor = distinct signal/mechanism),
indicator catalogs (each indicator × rule-type, own-words),
exchange index-methodology catalogs, calendar/event catalogs.
Parameter-grid families are allowed ONLY where the parameter is
mechanism-defining (different horizon/regime class); lookback or
threshold grids are variants by the v2 rule and are rejected as such.
Enter via a 1-lane pilot: pilot batch lane runs 2 weeks; expand to
4 only if its variant+weed ≤7.5% and duplicates/found ≤15%, same
gates as Stage 2. Prerequisite automation before Stage 3: bucketed
dedupe index (fingerprint + family/market/timeframe buckets) so
per-run dedupe does not scan/reason over the whole growing ledger —
at 10k–50k entries a naive scan is itself an allowance burn.

### Stage 4 — more parallel lanes (~200/day, upside only)
Runs/day 10 → up to 15 (wave lanes enabled ahead of rollover),
cap 12–15. Enter only if Stages 1–3 held quality AND allowance
headroom is proven over ≥4 weekly cycles at Stage 3 pace, or Dà
makes an explicit allowance/subscription decision. This stage is
not assumed in the headline projection.

### Auto-throttle (any stage, no permission needed to slow down)
- Rolling variant+weed >10% over last ≥300 raw, or canonical yield
  <90%: step back one stage (cap 12→8 or 8→5, batch/wave extras
  off), hold ≥2 weeks, diagnose by lane before re-advancing.
- Variant+weed 7.5–10%: hold stage, no advance.
- Duplicates/found >20% rolling 7 days, or found:accepted >3.5:
  lane saturation — cut that lane's cap or roll it early into a new
  partition (EXPANSION-WAVES.md) instead of mining it deeper.
- Raw/day up but canonical/day flat or down across two condense
  passes: throttle — pace is buying variants.
- D_low source share >15% of new candidates (baseline ~8%): hold.
- Allowance exhaustion or quota failures: immediately halve
  runs/day (disable lowest-yield lanes first), never cut gates;
  report to Dà the same day; resume after reset one stage below
  where it broke.
Meta-optimizer computes these weekly from condense + receipts,
writes pace-state.json, edits lane bodies via cron tools when a
stage/throttle change triggers, and logs evidence in
meta-optimizer-log.md. Lanes also self-check pace-state.json at run
start and obey any cap override there.

## Allowance risk (honest)

Free weekly allowance; its size and reset timing are not metered in
run receipts, so no stage here can guarantee it fits. What burns:
runs/day fixed overhead (context, ledger scan that grows with the
ledger, search), subagent spawns per run, and per-candidate
writing/validation/adversarial review. Condense and intake_tools
are local scripts — negligible. The plan funds the cap raise first
from efficiency (2 subagents/run cap, batch amortization, bucketed
dedupe) before asking for more total burn, and keeps runs/day at 10
through Stage 3 for the same reason.

If the allowance is exhausted: scheduled runs fail or stop until
reset; nothing is lost (ledger/candidates are on disk, receipts show
the gap), but intake stalls and Dà's other Muse use is starved —
that second cost is the real one. No silent burn: caps are ceilings
not quotas, throttle cuts runs before quality, and allowance
failures are a same-day report exception to lane silence.
Monitoring cadence: meta-optimizer weekly pace report (runs
attempted/failed, accepted/run, duplicates/found, variant+weed,
canonical/day, stage decision); Dà glance at usage weekly is
recommended until Stage 2 proves out; any exhaustion event triggers
the halving rule above and a stage review before re-ramping.

## What would change this plan

- Yield evidence: if retail lanes (weaker sources than academic)
  show variant+weed materially above the academic 5% baseline,
  Stage 2 waits and retail caps stay at 8 or drop to 5.
- Allowance evidence: exhaustion at Stage 1 pace means the binding
  constraint is allowance, not method — pace then needs Dà's
  subscription decision, and projections rescale to whatever
  runs/day the free tier sustains.
- Evaluator/data bottleneck: if canonical queue grows far ahead of
  operators/licensed data/registration, spend shifts there;
  raw count is never the goal in itself.
