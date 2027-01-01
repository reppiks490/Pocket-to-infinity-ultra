# Momentum-001 v2 audit (Leg B: B7 + B4) — 2026-12-24

Plain meaning: these 25 files are the honest version of momentum-001. Nothing here is
registered, backtested, or authorized for execution (registrations 0, pilot-001 0/5).
Originals and ledger untouched; v2 lives in `candidates/` beside this file, volatile
metadata in `sidecar.json`. The batch now proves the honest path: most candidates say
plainly that their data is licensed/not-in-hand and that AURA cannot execute them yet,
instead of passing shape checks by assertion.

## Batch-level changes (all 25)

- Per-observation honest evidence class: `observed` only for zero-cost/public data
  actually obtainable (7 observations); licensed/PIT/survivorship-free data is
  `needs_evidence` with a named `data_manifest_ref` {dataset, coverage, fields, access}
  (54 observations); cost/borrow model assumptions stay `inferred` (22). Derived series
  built from licensed panels inherit `needs_evidence`.
- `operator_requirements` + `executability_status` + `data_tier` + `distinctness_verdict`
  added to the candidate body (not metadata). No candidate is claimed `weighted_sum`/
  `executable_now`: rank/argmax/barrier/graph/stateful/panel needs are named instead.
- Ambiguous parameters pinned or split into `counted_variants` (REV6 hold, volume holds,
  shared-analyst weighting, dynamic/vol-managed formation, frog selection, SMA dividend
  treatment). No `_or_` parameter values remain.
- `source_commit` normalized to one pinned intake commit
  `53fae4c8ba7e33c3a251473c610bb6a93617db69` (was 3 SHAs in batch), with
  `source_commit_semantics` stating it is ingested-against, not candidate provenance (B2).
- Volatile metadata (`retrieved_at`, `lane`, `ingested_by`, `pepe_overlap_check`,
  original `mechanism_translation`/`variant_note`, original commit) moved out of body
  metadata into `sidecar.json` (identity hygiene). True provenance kept in body:
  author, source_title, publisher, publication_year, source_url, source_quality.
- `evaluation_contract.holdout_family: undeclared_not_evaluable` stamped on all 25 (B3):
  holdout identity/family rule still undefined, so none may be mistaken for protected.

## Counts

- Executability: `executable_now` 0; `needs_operator:<name>` 21;
  `needs_precomputed_panel:<name>` 4 (REV6 consensus panel, factor panel, residual panel,
  value-momentum panel).
- Data tier: `zero_cost_obtainable` 1 (SMA crossover, FRED price index);
  `licensed` 21; `unavailable_or_proprietary` 3 (crypto survivorship-free universe,
  factor-momentum undefined panel, geographic PIT HQ history).
- Observations: needs_evidence 54, inferred 22, observed 7 (83 total).
- Distinctness vs corpus: 4 counted variants/duplicates not to count as distinct
  (52-week-high, intraday last-half-hour, geographic, shared-analyst), 1 counted variant
  (country-index), 1 variant-risk unadjudicated (customer), 3 momentum overlays in the
  static-momentum trial family (dynamic, stop-loss, vol-managed); rest distinct
  mechanisms (factor momentum distinct but not reproducible yet).

## Named decisions (task items 1-4)

1. REV6: holding pinned to **6 months** (paper's focal first-six-month horizon; REV6
   spread reported over first/second six months). 12-month hold and excluded SUE/ABR are
   `counted_variants`, not silent candidates. academia.edu replaced by canonical DOI
   `https://doi.org/10.1111/j.1540-6261.1996.tb05222.x`. PIT consensus downgraded to
   needs_evidence (I/B/E/S PIT manifest).
2. Dual momentum: **kept bond-switch, fixed citation + hurdle to match**. Rule is now
   author GEM: S&P 500 12m must beat T-bills, else aggregate bonds; else US vs ACWI ex-US
   winner. Primary source is the author's GEM page (the source that supports the
   bond-switch rule); 2012 paper module recorded as counted variant.
3. Crypto: **long-only top quintile vs equal-weight universe benchmark**; unshortable
   bottom-quintile short removed (original + perp-liquid-subset recorded as counted
   variants). Tradability floor added ($100k 30d median dollar volume). Universe
   downgraded: survivor-only public APIs do not satisfy survivorship-free requirement.
4. Customer + factor momentum: data downgraded to needs_evidence with named manifests.
   Factor momentum marked **not-reproducible-yet** (`needs_precomputed_panel`): 65-factor
   list/construction/vintage unspecified; none invented.

## Validation

- All 25 v2 files + `sidecar.json` parse as JSON. Structural self-checks pass:
  single pinned commit, no volatile metadata in body, operator/executability fields
  present, every needs_evidence observation carries a manifest, no `_or_` parameters.
- `tools/intake_tools.py validate` on all 25: **25/25 BAD, all expected (Leg A scope)**:
  (a) 24/25 trip `evidence_class` vocabulary — validator has no `needs_evidence` class
  and treats `unavailable` as an error (the B4 laundering incentive); only SMA crossover
  (all observed/inferred) avoids this. (b) 25/25 trip missing
  `metadata.retrieved_at/ingested_by/lane` — deliberately moved to sidecar (B2 hygiene);
  validator must learn sidecar provenance. (c) 20/25 trip `duplicate fingerprint already
  in ledger` — correct: same candidate revised, not a new registration; loader needs
  supersedes semantics (B6). The 5 whose rule text changed (REV6, crypto, dual,
  vol-managed, volume) mint new fingerprints and need supersedes links to their originals.
  (d) source_url-already-in-ledger warnings on 23/25 — expected for a revision batch.
  No other validator errors (titles, contracts, budgets, authority fields all clean).

## Per-candidate audit

| Candidate | Changes made | Executability | Data tier | Distinct/variant verdict |
|---|---|---|---|---|

| analyst-revision-momentum-rev6 | Pinned holding_months=6 (paper's focal first-six-month horizon; 12m recorded as counted variant, not a second silent candidate). Exit/entry text and exit_rule_type de-ambiguated. Source academia.edu replaced by canonical DOI. PIT consensus + delisting returns downgraded observed->needs_evidence with manifests. | needs_precomputed_panel:point_in_time_consensus_revision_panel | licensed | distinct (earnings-revision signal, not price momentum); 12-month hold + SUE/ABR are counted variants/researcher DOF |
| commodity-futures-momentum-cross-sectional | Futures settlement returns + roll schedule downgraded to needs_evidence (licensed continuous history); costs stay inferred. | needs_operator:cross_sectional_rank | licensed | distinct (cross-sectional commodity rank; not TSMOM sign rule) |
| corporate-bond-momentum | Bond total returns and ratings/amounts downgraded to needs_evidence (licensed bond panel); distressed short leg flagged near-unborrowable in risk/audit, not silently assumed. | needs_operator:cross_sectional_rank | licensed | distinct (bond cross-section) |
| country-index-momentum-etf | MSCI index returns downgraded to needs_evidence (licensed); ETF prices/FX kept observed public with inception caveat. | needs_operator:cross_sectional_rank | licensed | counted variant in corpus: condensed into global within-country momentum cluster (condense report); distinct only within this batch |
| crypto-cross-sectional-momentum | FIXED unshortable leg: long-only top quintile vs equal-weight eligible-universe benchmark (excess-return objective); bottom-quintile short removed. Added tradability floor for holdings (30d median dollar volume >= USD 100k, major spot venue) as stated implementation filter; original $1M-cap long-short kept as counted variant. Universe/prices/market caps downgraded to needs_evidence: public APIs are survivor-only, survivorship-free history is licensed/proprietary. | needs_operator:cross_sectional_rank | unavailable_or_proprietary | distinct mechanism; v2 rule is an implementable long-only variant of the source long-short effect (deviation stated, original counted as variant) |
| currency-momentum-cross-sectional | Spot kept observed public; forward rates and bid-ask costs downgraded observed->needs_evidence (licensed forward panel). | needs_operator:cross_sectional_rank | licensed | distinct (currency cross-section incl. forward component) |
| customer-momentum-economic-links | PIT customer disclosures + matched returns downgraded observed->needs_evidence with manifests (resolves variant_note contradiction). | needs_operator:network_graph_adjacency | licensed | variant-risk: condense near-miss vs customer-supplier economic-link candidate (score 0.363, not merged); not proven distinct in corpus until adjudicated |
| dual-momentum-global-equities | RULE/CITATION ALIGNED: kept bond-switch defensive leg and cited the source that supports it (author GEM page/book), and fixed the hurdle to the GEM rule: S&P 500 12m total return must beat T-bills (was >0), else aggregate bonds; winner of US vs ACWI ex-US otherwise. Paper T-bill-module variant recorded as counted variant. Index TR downgraded to needs_evidence; T-bill leg added observed public. | needs_operator:argmax_switch | licensed | distinct (single-asset GEM switch; not Faber five-sleeve timing) |
| dynamic-momentum-crash-managed | Pinned formation t-12..t-2 skip-1 (standard WML; no-skip counted variant) and exposure cap 2.0x as stated implementation guard (uncapped original counted variant). PIT universe + ex-ante vol downgraded to needs_evidence. | needs_operator:state_contingent_scalar_sizing | licensed | overlay variant of static equity momentum (distinct sizing mechanism; same trial family, not an independent strategy count) |
| faber-ten-month-sma-tactical-allocation | Asset-class index TR downgraded to needs_evidence (licensed; ETF proxy counted variant); T-bills kept observed public. | needs_operator:sma_threshold_switch | licensed | distinct (five-sleeve trend timing; not dual-momentum argmax) |
| factor-momentum-everywhere | Marked not-reproducible-yet: factor list, construction, weighting and data vintage must be pinned from source before evaluation; factor returns + PIT characteristics downgraded to needs_evidence. No factor list invented. | needs_precomputed_panel:characteristic_factor_return_panel_65 | unavailable_or_proprietary | distinct mechanism but NOT reproducible yet: 65-factor list/construction/vintage unspecified in file or pinned here |
| fifty-two-week-high-proximity | All price/universe/delisting observations downgraded to needs_evidence (CRSP PIT); derived trailing high inherits licensed-input status. | needs_operator:trailing_maximum_and_cross_sectional_rank | licensed | duplicate/variant in corpus: same George-Hwang rule as breakout-orb 52-week-high-nearness-long-short (review B1); do not count as distinct |
| frog-in-the-pan-gradual-information | Pinned selection: momentum deciles conditioned on discreteness terciles (long gradual winners / short gradual losers) as stated implementation pin to verify against source before registration; vague 'favor' removed. Daily returns/universe/derived scores downgraded to needs_evidence. | needs_operator:daily_sign_count_and_conditional_sort | licensed | distinct (path-shape conditioning of momentum) |
| geographic-lead-lag-momentum | HQ locations/industry/returns downgraded to needs_evidence; PIT HQ history flagged unavailable_or_proprietary (source used largely most-recent ZIP = look-ahead risk stated). | needs_operator:peer_group_aggregation | unavailable_or_proprietary | counted variant in corpus: condensed into production-complementarity peer-momentum cluster (condense report) |
| industry-momentum-rotation | Prices/caps/classification/derived industry returns downgraded to needs_evidence (CRSP/Compustat PIT). | needs_operator:group_aggregation_and_rank | licensed | distinct (industry-portfolio unit; related to but not single-stock momentum) |
| intraday-momentum-last-half-hour | 30-min bars downgraded observed->needs_evidence (multi-year intraday history is licensed). | needs_operator:intraday_time_window_sign | licensed | counted variant in corpus: Gao et al. cluster canonical is breakout-orb first-half-hour candidate (condense report); do not count as distinct |
| overnight-return-continuation-tug-of-war | Open/close/VWAP downgraded to needs_evidence; added missing market_capitalization observation (input was undeclared) as needs_evidence. | needs_operator:return_decomposition_and_execution_window | licensed | distinct overnight leg; corpus near-miss overnight variants flagged in condense report, adjudication still owed |
| residual-momentum | Stock returns + derived loadings/residual signal downgraded to needs_evidence; Ken French factors kept observed public. | needs_precomputed_panel:rolling_factor_residual_panel | licensed | distinct (factor-residual signal vs raw momentum) |
| shared-analyst-connected-momentum | Pinned weighting=value (equal-weighted recorded as counted variant; was value_and_equal_reported). Coverage links + returns/caps downgraded to needs_evidence (I/B/E/S PIT + CRSP). | needs_operator:graph_adjacency_weighted_peer_return | licensed | counted variant in corpus: condensed into production-complementarity peer-momentum cluster (condense report) |
| sma-crossover-band-index-timing | Pinned dividend_treatment=price_index_excluding_dividends (source rule); removed undeclared dividend-series observation. Daily closes kept observed public (FRED). Only zero-cost candidate in batch; still needs stateful operator, not plain weighted_sum. | needs_operator:stateful_band_threshold_sma | zero_cost_obtainable | distinct (single-index band timing; related to Faber but different rule/universe) |
| stop-loss-momentum | Daily OHLC + monthly returns downgraded to needs_evidence (CRSP PIT). | needs_operator:per_name_barrier_exit | licensed | overlay variant of static equity momentum (barrier exit; same trial family) |
| time-series-momentum-futures | Futures excess returns/vol/roll downgraded to needs_evidence (licensed panel); eligible-universe list flagged unspecified and required in manifest before evaluation (not invented here). | needs_operator:sign_and_inverse_volatility_scaling | licensed | distinct (own-history sign; not cross-sectional rank) |
| value-momentum-everywhere-combo | Eight-market returns + book/market + derived vol downgraded to needs_evidence; per-market value-signal construction flagged as precomputed panel requirement. | needs_precomputed_panel:multi_market_value_momentum_panel | licensed | distinct combo mechanism; overlaps value and momentum families for trial counting |
| volatility-managed-momentum | Pinned base WML formation t-12..t-2 deciles (was 'standard momentum sort' unpinned; alternatives counted variants). Daily returns + derived portfolio variance downgraded to needs_evidence. | needs_operator:rolling_realized_variance_scalar_sizing | licensed | overlay variant of static momentum; distinct scaler from Daniel-Moskowitz state conditioning (same trial family) |
| volume-conditioned-early-stage-momentum | Pinned holding_months=12 primary (was 6/12/24/36 evaluation menu = unchosen DOF; other horizons counted variants). Returns/volume/shares downgraded to needs_evidence (CRSP). | needs_operator:two_dimensional_double_sort | licensed | distinct (return x turnover cell mechanism) |

## Remaining blockers before registration (not Leg B)

Leg A validator/convention v2 (needs_evidence as valid registrable state, sidecar
provenance, canonical body), B1 structured fingerprint + corpus adjudication, B3
holdout/family definition, B6 loader with supersedes/idempotency. Until then this set
is v2-ready as an honest proof batch, not registrable, and counts as 25 revised
candidates (fewer distinct), 0 registered, 0 evaluated.
