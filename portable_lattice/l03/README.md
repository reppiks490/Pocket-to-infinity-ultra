# Lattice L03 — UTC-second grid observation ledger

Count exact expected timestamps in a half-open UTC time window, and
separate supplied observations into observed grid points, excess duplicate
occurrences on-grid, off-grid occurrences inside the window, and
out-of-window occurrences. Compact missing spans into half-open gap ranges.
Useful for checking a caller-supplied sampling schedule, log completeness
relative to a known expected grid, or comparing ingestion batches. All
committed input is synthetic. The tool cannot establish provider coverage,
source availability, event absence, or completeness beyond the supplied
observations and caller-chosen window/grid.

Requires Python 3.10+ (verified on 3.12.16), no dependencies, network,
accounts, installations or writes to caller inputs.

```sh
python3 -I -B grid_coverage.py < example.json
python3 -B -m unittest -v test_grid_coverage
sha256sum -c SHA256SUMS
```

Direct API: `coverage(start, end, step_seconds, observations)`. CLI reads
one strict UTF-8 JSON object exactly containing those four keys. A
timestamp is exactly `YYYY-MM-DDTHH:MM:SSZ`, Gregorian year 0001–9999,
valid day and time, canonical uppercase UTC Z, whole seconds. Offsets,
fractional seconds, local time, leap seconds, malformed dates and non-text
values refuse. Integer timestamp differences use exact datetime
day/second arithmetic, not floating POSIX timestamps. End must be >= start.
The step is a positive integer in seconds, not a calendar interval.

## Observation and result contract

- Expected timestamps are precisely `start + k * step_seconds < end`
  for nonnegative integer k. A final partial bucket is expected if its
  start is in the window; the final missing range ends at end, not beyond.
  Zero-width windows expect no buckets. A step larger than a nonempty
  window produces one expected timestamp (start).
- A timestamp is on-grid only if it equals an expected timestamp. An
  off-grid timestamp within a bucket does **not** mark that bucket
  observed. Out-of-window classification precedes alignment; a sample
  equal to end is outside. No nearest-neighbor or time rounding.
- `observed_buckets` counts unique observed grid timestamps,
  `duplicate_on_grid_observations` is excess occurrences over one per
  observed timestamp, `off_grid_observations` and
  `out_of_window_observations` count every occurrence (including repeats).
  Conservation: expected = observed + missing; supplied total = observed +
  duplicates + off-grid + out-of-window.
- Sorted `observed_points`, `off_grid_points` and
  `out_of_window_points` preserve timestamp/multiplicity;
  out-of-window points label before_start or at_or_after_end.
  `gap_ranges` lists sorted compact, contiguous missing grid spans:
  start inclusive, end exclusive, number of missing grid timestamps.
- `observed_fraction` contains the exact observed/expected count ratio
  (integer numerator and denominator), null when expected is zero.
  No floating percentage, imputation, interpolation, source-wide inference,
  timezone conversion, resampling, calendar recurrence, or provider call.
  `observation_only: true` makes this distinction machine-readable.

## Limits and safety

Input cap 1 MiB UTF-8; max 20,000 timestamp observations and 10,000 expected
grid points; step 1..31,622,400 seconds (366 days). Direct API has identical
point/step limits. Duplicate JSON object keys, extra transport fields,
malformed JSON, real numbers in integer transport, and invalid input refuse
with static error to stderr, exit 2, no partial stdout. Successful CLI
emits sorted deterministic JSON and exit 0. The ledger includes timestamps,
so retain sensitive logs privately; no private data appears in this package.

Original project-specific standard-library implementation. No copied
third-party code, license grant, or dependency. Owner's release/licensing
decisions stand. Starting base `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`.
Claim #1 comment 8243496932. Distinct from calendar/date/timezone fixtures,
categorical distribution drift and bitemporal retrieval. No shared registry,
live service, or deployment change. Next: shared integration lead independently
verify exact pinned source before considering integration.
