# AQ02-V2 · Chart Export Forensics Lab

Dependency-free offline Python CLI and callable to inspect the *structure* of OHLC chart export CSVs, separate likely synthetic structures from regular timestamp shapes, and identify missing or blank profile/footprint fields. Does not reconstruct, fetch, trade on, verify, or claim ownership of market data. It never concludes that prices are genuine or that raw tape is available. All shipped samples are fictional.

## Run

```sh
python3 -I -B chart_forensics.py --timestamp-unit seconds < synthetic_bricks.csv
python3 -I -B test_chart.py -v
```

The sample produces 4 observed rows, 3 brick transitions (2 continuations and 1 reversal), a fixed-brick candidate, one repeated timestamp, and 4 blank values in each MP POC/VAH/VAL and delta column. No actual market data is used. The callable audit_csv(data, unit) accepts UTF-8 bytes and returns the report or raises Refusal with code and optional row.

## Input and refusals

UTF-8 comma-separated CSV (optional BOM), exact one time/timestamp column, open/high/low/close, optional all four raw_open/raw_high/raw_low/raw_close reference columns. Case-insensitive header labels with trimmed and normalized whitespace/underscores (duplicate normalized labels refused). Other columns are not executed or used for price inference; only explicit known profile/footprint label counts are reported. Timestamp unit must be specified: seconds or milliseconds since Unix epoch, or ISO datetime with seconds and explicit Z or numeric offset. Subseconds are exact microseconds; no magnitude-based unit inference. Prices are bounded decimal strings with up to 18 integer and 12 fractional digits, no float conversion, exponents, NaN, Inf or repair; highs/lows must enclose open/close. Rows kept in input order: no sorting, deduplication, resampling or imputation.

Limits: 1 MiB input, 10,000 data rows, 128 columns, 65,536 characters per cell, 128 normalized header characters. Exceeding limits or malformed/ambiguous input reports typed error and exit 2, with 1-based CSV record/line indicator where available. Pass an intentionally bounded representative local export; do not join disjoint samples or assume resulting classification applies to a larger unseen file. No filename- or provider-based inference. Report success exit 0, even ambiguous; not a data-quality certificate.

## Evidence and classifications

- Timestamps: count repeated observations (total minus distinct), equal adjacent transitions, backwards transitions, distinct positive deltas and unique positive mode with its count. Exact cadence only if every adjacent delta is positive and identical; otherwise null. Cadence and mode describe observed spacing, not the source timeframe or session coverage. Positive mode ties remain null.
- Fixed brick: all absolute open-close bodies equal and nonzero. For each adjacent pair, same-direction continuation requires current open equals prior close; opposite-direction reversal requires current open equals prior open (2x close displacement given equal body). Require all at least 3 transitions pass and nondecreasing timestamps; duplicates allowed and reported. Wicks allowed. This is a narrowly scoped Renko-style candidate, not proof of chart settings, source, all Renko variants, or actual prices.
- Heikin-Ashi: compare current open against prior (open + close)/2 exactly. Require ≥3 transitions with ≥2 preceding nonzero bodies, all exact, strictly increasing unique timestamps. Without reference OHLC, only an open-recurrence candidate. With all four explicitly supplied raw reference columns, additionally compare each HA close to (raw O+H+L+C)/4, HA H to max(raw H, HA O, HA C), HA L to min(raw L, HA O, HA C). First HA open has no known preceding bar and is not verified; supplied reference data itself is not authenticated. Conflicting reference forces ambiguous result. HA rounding may create false negatives; no configurable fuzzy tolerance or claimed validation of other chart types.
- Classification precedence: insufficient rows, backwards timestamps, contradictory references or evidence conflict → ambiguous; then HA reference-consistent; HA open candidate; fixed-brick candidate; strictly regular timestamps with varied, non-all-zero bodies and no candidate → regular_timestamp_ohlc_shape; otherwise ambiguous. This last label is not proof of ordinary/genuine market candles. Coincidental exact patterns can occur.
- Profile/footprint: count blank (empty/whitespace) and nonblank cells for exact listed labels including MP POC/VAH/VAL, volume/session profile, bid/ask, delta, buy/sell volume and other explicit footprint labels. Absent inventory is distinct from all blank. Nonblank values, including any textual sentinel, do not prove meaningful levels or per-price ladder; the tool does not interpret those values, and ladder verification is always false. Unknown column naming conventions are not discovered by fuzzy matching. Never derive bid/ask, per-level delta or tick tape from ordinary candles.

Official primary explanations (algorithm references, not code): TradingView [Heikin-Ashi formulas](https://www.tradingview.com/support/solutions/43000619436-understanding-heikin-ashi-charts/), [Renko continuation/reversal](https://www.tradingview.com/support/solutions/43000481040-what-do-renko-wicks-mean/), [non-standard data limitations](https://www.tradingview.com/pine-script-docs/concepts/non-standard-charts-data/). The implemented audit is original and conservatively scoped. No external data or dependencies.
