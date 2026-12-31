# AQ02-V2 price-grid increment

Standalone offline companion to Chart Export Forensics Lab. The original candidate source and ZIP remain unchanged. This utility checks exact alignment to a caller-declared decimal grid (tick size and origin), including negative prices and nonzero origins, and reports evidence from an optional reference OHLC grid. It does not authenticate source data, verify actual prices, obtain tick information, calculate or place trades, or reconstruct tape. All shipped fixtures are fictional.

```sh
python3 -I -B price_grid.py --tick 0.1 --origin 0.05 < synthetic_grid.csv
python3 -I -B test_grid.py -v
```

Optional separate `--reference-tick` and `--reference-origin` must both be provided, only when all four raw_open/raw_high/raw_low/raw_close columns are present; otherwise provided reference columns use the same declared chart grid. The callable `audit_csv(data, tick, origin, reference_tick=None, reference_origin=None)` takes UTF-8 bytes, decimal strings and returns a receipt or raises Refusal. Never guess tick size or origin from data.

## Exact arithmetic and interpretation

Parse prices/grid values as signed decimal strings of up to 18 integer and 12 fractional digits; no exponents, nonfinite values, missing or blank prices. Scale by 10^12 to arbitrary-precision integers; no floating-point or Decimal rounding context. Tick must be strictly positive. For each value p, origin o and tick t, floor index q and residue r are divmod(p-o,t), so 0≤r<t even for negative p. Aligned iff r=0. Nearest index is q or q+1 according to comparison of 2r with t; exact half-tick ties choose the even lattice index (relative to the declared origin). Signed nearest residual = p-o-nearest*t; positive means value above nearest grid point, negative below. Outputs use canonical plain exact decimal strings for residuals, integer indices relative to each grid. This is an evidence audit only: no prices changed.

Report per-field aligned/off-grid, ties, positive/negative signed residual counts, min/max signed, max and sum absolute nearest residual; per-row all-aligned/off-grid and invalid OHLC range (valid numeric prices remain assessed but range inconsistencies explicitly counted). Bounded first 40 off-grid examples preserve source, record number (1-based with header as 1), field, floor/nearest indices and residues, tie flag. Total omitted examples reported. Raw price cells are not echoed as raw values, but indices plus grid and residual can reconstruct individual sampled prices; do not share a real user's receipt publicly.

If reference columns exist, reports include separate grid stats and per-cell corresponding chart/reference alignment categories. Relation of two grids assesses infinite mathematical lattices: same (mutual subsets), chart subset, reference subset, intersecting or disjoint, by exact step divisibility, origin difference and gcd. That relation is *not* paired price equivalence, actual instrument metadata, identity, or authentication. Averages and other synthetic candles can legitimately be off-grid. Both aligned and off-grid values lack feed/source proof. No inference about market validity or tradability.

## Limits / refusal

UTF-8 CSV, comma-separated with optional BOM, required open/high/low/close headers, optional all four raw_* fields. Whitespace/case/underscores normalized in labels; duplicate/missing/partial reference headers refused. Additional columns ignored. 1 MiB request bytes, 10,000 data rows, 128 columns, 65,536 characters per cell, 128 characters per normalized header. No CSV auto-detection, timestamps, source lookup, resampling, repair, imputation or price-to-order transformation. Malformed requests exit 2 with typed error, record number where available; normal reports exit 0 even all off-grid or OHLC-range-inconsistent. For private real files authorized usage is a separate decision; originals and reports are not to be uploaded automatically.

Test suite contains a fictional exact integer-cent oracle sweeping 181 signed values and four fields (724 cells); every off-grid residual/index tested through bounded chunks so the sample cap cannot hide cases. Other controls: nonzero origin, half-ties, big prices at 12 decimal digits, separate grid relations, malformed/refusal, 10,000/10,001 bounds, saved synthetic replay.
