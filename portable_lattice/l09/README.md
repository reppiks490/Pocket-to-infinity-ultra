# Lattice L09 — half-open interval conflict ledger
Original offline standard-library Python 3.10+ implementation. This computes
durations of supplied integer intervals, not sampled points (L03), calendar
availability, scheduling decisions, or source completeness.

CLI:
```sh
python3 -I -B interval_ledger.py < example.json
python3 -B -m unittest -v test_interval_ledger
sha256sum -c SHA256SUMS
```

API: `analyze(window, intervals)`. One UTF-8 JSON envelope of at most 1 MiB,
exactly `{"window":[start,end],"intervals":[{"id":"unique","start":n,"end":m}]}`.
Endpoints are literal signed 32-bit integers, no boolean/float, all ranges
half-open. Inverted ranges, duplicate IDs (even outside window), blank IDs,
invalid Unicode, overlong IDs (>128 UTF-8 bytes), more than 2,000 intervals,
duplicate JSON object keys and malformed fields fail closed. An empty
window has no segments, no positive overlap, no peak. A zero-length interval
is classified separately, regardless of endpoint. JSON integer units are
caller-declared, not timestamps. CLI errors are fixed stderr JSON with code
INVALID_INPUT and exit 2; no partial stdout.

Every positive-length interval is clipped to the window. Classification:
fully_inside, clipped, outside (including boundary-only contact or an empty
window), or zero_length. Input per-interval and total durations distinguish
inside and outside. The sweep removes endings before adding starts. Positive-
length consecutive event spans partition the window with exact concurrency
and kind gap (0), covered (1), overlap (>=2). Witness IDs are the first eight
lexicographically sorted active IDs, with exact omitted count. IDs are
literal and not normalized; result may reveal them.

Union is duration with concurrency >=1; double_covered is duration with
concurrency >=2, not twice the elapsed duration. Multiplicity is integral of
concurrency over the window. Excess multiplicity = multiplicity minus union.
Histogram gives exact duration per observed concurrency. Conservation verifies
window = gap + union, raw interval duration = inside + outside, full input
count classification, and sweep multiplicity = total clipped duration.
These checks say nothing about unprovided intervals. Runtime is bounded
by the interval cap, at most 4,002 endpoint positions, bounded strings and
eight witness IDs per span; active sets sorted at each event. No network,
provider, calendar connection, dynamic dispatch, external dependencies,
input code execution, or filesystem writes in the utility.

Sample is synthetic: clipped intervals, touching endpoints, empty interval,
outside interval, one gap and overlapping intervals. Tests also include
250 independent seeded brute-force comparisons and 17 invalid input cases.
