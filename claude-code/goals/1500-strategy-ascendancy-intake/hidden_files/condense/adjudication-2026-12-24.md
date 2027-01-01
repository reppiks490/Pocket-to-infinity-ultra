# Retro-adjudication — B1 pairs + duplicated source URLs (2026-12-24)

Plain meaning: every near-duplicate pair Pepe named, and every duplicated
`source_url` in the ledger (15 URLs, 31 rows), now has a recorded verdict —
`distinct_because` or `variant_of` — per Convention v2 §5. Where the condense
registry (`condensed-registry.json`, 691 canonical + 15 variants + 21 weeded
= 727) already merged a pair, this file agrees and says so. Where it kept
both as canonical, this file contradicts it explicitly with reasons; those
5 contradictions mean the adjudicated-distinct ceiling is **686**, not 691,
until a condense rerun absorbs them. Nothing here deletes or edits a
candidate; variants keep their files/ledger rows and count in the trial
ledger. Verdicts are own-words mechanism judgements from the candidate
bodies (parameters quoted), not source-text reproduction.

Canonical pick rule: the body whose parameters match the cited rule most
completely / whose lane fits the mechanism; the other is `variant_of` it.
`variant_of` targets are given as slug + legacy rfp-v1 (legacy bodies have
no structured_core, so no rfp-v2 exists yet — never invented).

## B1 pairs

1. **52-week-high** — `breakout-orb/52-week-high-nearness-long-short`
   **variant_of** `momentum/fifty-two-week-high-proximity`
   (rfp-v1:3369557823306595fca0fccf2cc61971303ada9e8199ff228d1db6e422c1bd33).
   Same rule, same parameters (12-month anchor, top/bottom 30%, 6-month
   overlapping hold), same source URL. Re-laning, not a second strategy.
   ⚠️ Contradicts condense registry (both canonical).
2. **Intraday last-half-hour (Gao et al.)** —
   `momentum/intraday-momentum-last-half-hour` **variant_of**
   `breakout-orb/gao-first-half-hour-last-half-hour-momentum`
   (rfp-v1:ccda58d6b6b39b80ea128fb49679623a10c0031236c96f28df62942ba4ad8cb9);
   likewise `seasonality-calendar/intraday-first-half-hour-predicts-last`
   **variant_of** the same canonical. Same prior-close→10:00 signal,
   15:30–16:00 trade. ✅ Agrees with registry (both already variants).
3. **Treasury on/off-the-run** —
   `mean-reversion/treasury-on-off-the-run-convergence` **variant_of**
   `statarb-pairs/treasury-on-off-run-convergence`
   (rfp-v1:0b26194237740ecf81b4b76f4c0cb3237a28061610032677acc60e43fd81d03f).
   Same long-seasoned/short-benchmark convergence over one auction cycle,
   same source URL; DV01 hedge detail is a parameter, not a new mechanism.
   ✅ Agrees with registry.
4. **Variance risk premium timing (Bollerslev–Tauchen–Zhou)** —
   `options-structures/variance-risk-premium-equity-timing-btz`
   **variant_of** `volatility/variance-risk-premium-equity-timing`
   (rfp-v1:750524fd1364e9069318bf0af055699d0be734f580442fe0e27da2fffc6b39bb).
   Same implied-minus-realized variance signal scaling broad equity exposure
   over a 3-month horizon, same source URL. Tercile/full-half-cash vs
   continuous scaling and quarterly vs monthly rebalance are parameter
   variants, counted as trials. ⚠️ Contradicts registry (both canonical).
5. **Betting against beta (Frazzini–Pedersen)** —
   `volatility/betting-against-beta-median-split` **variant_of**
   `carry-macro/betting-against-beta-leveraged-low-beta`
   (rfp-v1:e18cdff78bef2010d8cb5fb39aa4bd795345bb15577a15a969680f3e02ece431).
   Same beta-neutral long-low/short-high construction, legs scaled to unit
   beta, monthly, same source URL. Median split + shrunk beta vs
   rank-weighted all-asset weighting is a weighting variant.
   ⚠️ Contradicts registry (both canonical).
6. **Bollinger BandWidth squeeze** (identical slug, two lanes) —
   `volatility/bollinger-bandwidth-squeeze-breakout` **variant_of**
   `breakout-orb/bollinger-bandwidth-squeeze-breakout`
   (rfp-v1:5c56a0c1c1b262a8eac5640b312b9fd98bf2769bac99d66e624ec7ace5435857).
   Same squeeze-then-first-close-outside-20-period-2σ-bands rule; 125- vs
   126-period lookback is a parameter neighbour. ✅ Agrees with registry.
   Slug collision: always disambiguate by path.
7. **VIX-conditioned liquidity-provision reversal** (identical slug) —
   `microstructure/vix-conditioned-liquidity-provision-reversal`
   **variant_of** `mean-reversion/vix-conditioned-liquidity-provision-reversal`
   (rfp-v1:4fdffe6c709702c5f3f53ecb447f34dd49c8b484053e75cc4826f63b9aacd6b0).
   Same weekly loser-winner reversal scaled by VIX state (5-day formation/
   holding, extreme deciles); lagged vs threshold conditioning is a
   parameter/timing variant. ✅ Agrees with registry. Slug collision:
   disambiguate by path.

## Duplicated source URLs (remaining groups)

8. **Overnight tug-of-war, two URL spellings of one paper** —
   `seasonality-calendar/overnight-persistence-close-to-open`
   **variant_of** `momentum/overnight-return-continuation-tug-of-war`
   (rfp-v1:6ddcc5e2bf31b2ef0f487ee1b23f3e589f74d041fb2dcf9033a4eb21862e136f):
   same prior-month overnight-return sort held close-to-open only; the URL
   check alone misses it because the two bodies cite different host paths
   for the same paper — exactly why rfp-v2 + adjudication exist.
   ⚠️ Contradicts registry (both canonical).
   - `microstructure/overnight-intraday-tug-of-war` **distinct_because** it
     trades both components (overnight winners overnight *and* intraday
     winners intraday), a different portfolio from the overnight-only leg.
   - `mean-reversion/overnight-winner-intraday-fade` **distinct_because**
     opposite segment and sign: it fades overnight winners during regular
     hours rather than holding them overnight.
9. **Dispersion / implied correlation** —
   `options-structures/dispersion-short-index-long-single-name-vol`
   **variant_of** `volatility/implied-correlation-dispersion-index-vs-constituents`
   (rfp-v1:645a8e7982407ae80dc13b196f9d98e3c260973476234a3f88c0f1e437c0cb9d).
   Same short-index-variance/long-constituent-variance trade, monthly,
   daily delta hedge, same source URL; straddle vs variance expression is
   an implementation variant. ⚠️ Contradicts registry (both canonical;
   condense report listed it only as a near-miss pair).
10. **Kernel pattern triple** (one URL, three bodies) —
    `kernel-double-bottom-neckline-breakout`,
    `kernel-rectangle-band-breakout`, `kernel-triangle-converging-boundary-breakout`
    each **distinct_because** pattern geometry and trigger differ (W-pattern
    neckline break vs flat-band close beyond tolerance vs converging
    boundary break); shared smoothing method is a tool, not the strategy.
    ✅ Registry keeps all three canonical; agreed. (N2: prefer a canonical
    publisher/author link over the current host in future manifests.)
11. **Alexander filter vs Sullivan narrow channel** (shared rehosted doc URL)
    — **distinct_because** stop-and-reverse on an x% trailing-extreme filter
    vs breakout after narrow-channel compression with fixed hold are
    different entry mechanisms. ✅ Registry agreed. N2 flag: docshare.tips
    is a rehost; replace with a canonical source link at next packaging and
    record `source_verified_against` honestly.
12. **Brock–Lakonishok–LeBaron pair** —
    `breakout-orb/brock-lakonishok-lebaron-trading-range-break-band` vs
    `momentum/sma-crossover-band-index-timing` **distinct_because** the
    first is an event rule (close beyond a 50/150/200-day range by a 1% band,
    fixed 10-day hold), the second a state rule (long while price is >1%
    above its 200-day average, flat below). Same paper, different trades.
    ✅ Registry agreed. N2 flag: technicalanalysis.org.uk rehost.
13. **Opening-auction imbalance fade** —
    `microstructure/opening-auction-extreme-imbalance-fade` **variant_of**
    `microstructure/witching-day-opening-liquidity-shock-fade`: same
    fade-extreme-opening-move-vs-fair-value, exit mid-morning; witching-day
    restriction is an event filter parameter. ✅ Agrees with registry.
14. **Option-expiry strike pinning** —
    `options-structures/expiration-strike-pinning-fade` **variant_of**
    `microstructure/option-expiry-strike-pinning`: same fade toward the
    max-open-interest expiring strike on expiration day.
    ✅ Agrees with registry.
15. **Aggregate-vol beta vs idiosyncratic-vol puzzle** (shared AHXZ URL) —
    **distinct_because** signal differs: loading on aggregate volatility
    innovations (ΔVIX beta quintiles) vs residual idiosyncratic volatility
    level quintiles. Same paper, two anomalies. ✅ Registry agreed.
16. **Volatility-managed exposure** (ledger-only pilot row) — pilot-001
    "Inverse prior-month variance scaling of broad equity index exposure"
    **variant_of** `carry-macro/volatility-managed-factor-exposure`; the
    pilot row has no candidate body and is already weeded
    (`duplicate_mechanism_no_body`). ✅ Agrees with weed list.

## Restated counts

Raw ledgered 727 = canonical 691 + condensed variants 15 + weeded 21
(condense pass). This adjudication reclassifies 5 canonical pairs
(items 1, 4, 5, 8, 9) as canonical+variant, so adjudicated-distinct ≤ 686
with variants ≥ 20, pending a condense rerun that absorbs these verdicts
(the rerun should consume this file rather than re-derive it). Quote:
"727 ledgered, 686 adjudicated-distinct ceiling, 20+ variants, 21 weeded,
0 registered, 0 evaluated." All variants above count as trials in the
programme family (`ascendancy-intake-programme-v1`) whether or not they are
ever registered.
