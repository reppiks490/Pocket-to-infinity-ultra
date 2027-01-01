# retail-ict-smc 2026-12-25 run1

{
  "adjudications": 8,
  "cap": 8,
  "counts_after": 832,
  "counts_before": 828,
  "date": "2026-12-25",
  "distinct": 4,
  "duplicates": 0,
  "found": 12,
  "lane": "retail-ict-smc",
  "needs_evidence": 4,
  "raw_accepted": 4,
  "stage": 1,
  "validate": "errors=0 (4 files, convention_v2)",
  "variants_recorded": 6,
  "weeded": 2,
  "adjudication_detail": "ledgered distinct: IPDA-60d (horizon/regime class quarterly vs intraday; checker dissent variant-of-house recorded in body risk), CISD (checker distinct), 8:30 news-candle (event regime class; checker dissent variant-of-house), BOS continuation (checker distinct). variants_recorded pre-ledger (not ledgered per 2026-12-25 pace rule): TGIF variant_of silver-bullet/house, MMBM variant_of PO3/house, weekly-profile variant_of PO3, BPR variant_of FVG-retest, IRL/ERL framework variant_of FVG/OB, IFVG variant_of breaker/FVG. weeded: rejection-block (unpinned rules), unicorn (near-duplicate confluence). rfp-v2 unique all 4, no source_url/title collisions."
}

Ledgered (distinct, needs_evidence):
- ict-ipda-60day-quarterly-shift-reversal-fx-gold.json
- ict-cisd-delivery-state-flip-btc-eth.json
- ict-830-news-candle-sweep-shift-index-gold.json
- ict-bos-pullback-continuation-fx-swing.json

Next owner: Muse condense/registration lane; dependency: authorized data manifests + holdout pin before any evaluation. Lane quota 12/75.
