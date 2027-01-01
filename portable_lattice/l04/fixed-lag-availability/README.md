# L04-V3-G — explicit fixed-lag point-in-time availability

A fixed synthetic offline query-path diagnostic of ordinary supplied research
data chronology. C covers an exact two-dimensional effective×known rectangle;
D combines entities, E translates query coordinates and F compares two
histories. G evaluates only caller-declared diagonal paths in ONE same
receipt-bound C surface. For effective instant t, known query cutoff is
t+lag, a fixed caller parameter, not inferred delay, measured source
availability, optimization, recommendation, forecast, actual authorization,
source truth, provider access or extrapolation.

Input exactly query_request (complete existing C entity/allow-set/A surface
input), query_receipt_sha256 (SHA256 of actual C canonical sorted compact
ASCII-escaped JSON without LF), effective_start/effective_end (literal
RFC3339 UTC seconds, half-open, zero duration supported), lags_seconds
(ordered 1..8 distinct exact nonnegative JSON integers from 0 through
315537897599 inclusive, full supported Gregorian seconds span; booleans
and noninteger tokens rejected). Actual C recomputes A and exact original
selector validation for ALL supplied rows, including outside/future rows,
then receipt must match. Caller effective projection may extend outside
source rectangle; outside comparisons explicitly unavailable. No query
outside either source effective or source known half-open domain.

Exact integer arithmetic on Gregorian seconds before any shifted coordinate
formatting, so extreme lags do not overflow datetime. Independently construct
event cuts from nominated entity effective/recorded coordinates, C actual
cell boundaries, source window bounds and requested projection. Recorded/
known boundaries translated by minus each fixed lag. Clip to projection,
compare direct latest-effective then recorded selection at every distinct
integer segment endpoint with actual single containing C cell identity
and status. Each side constant between events. For every lag classify
allowed_selected, disallowed_selected, no_selection, outside_domain.
Outside_domain is not interpreted as absence. No selected identity/payload
or source values emitted; adjacent identical status vectors merged, no
irrelevant raw event cut points emitted. Counts exact durations in integer
seconds along explicit path, not 2D area or statistical probability.

Each segment has available_mask and allowed_mask (bit strings in caller
lag order), per-lag exact status durations, joint mask duration counts,
common (all lag points inside source domain), partial (some but not all),
outside-all partition. Common all/any allowed counts restricted to common
domain; partial_any_observed_allowed explicitly partial only, never infer
missing lag's status. Zero projection unavailable; no common domain
unavailable even if partial observed; full common domain only if every
lag point supported everywhere. No automatic lag selection, tuning,
threshold search or inferred chronology. Hashes are reproducibility,
not authenticity/privacy.

Falsifier: one revision effective0 recorded2, allowed, original 4×4 C
window, caller path t∈[0,4), lags0 and2. Both have allowed duration2 but
lag0 has two no-selection seconds, lag2 two outside-domain seconds.
Common all-allowed duration zero; partial observed does not establish
common agreement. Second fixture late older revision and multiple cutoffs.

Caps inherited C/A; G 2MiB raw/canonical input, 8MiB output including LF,
8 lags, ≤2048 atomic path segments, bounded independent endpoint scan
work ≤2,000,000. No dense timestamp expansion. Strict UTF8/duplicate
JSON keys, original scalar and calendar bounds, stale/malformed refusal.
Three fixed exact source size/SHA preflight before same-buffer C compile,
nested fixed original loaders; no arbitrary code/source selection,
trusted interpreter/stdlib/OS. Dependencies exact reviewed original
remote E ZIP 74cfdf112edb982345f68ea16bbdbc50f34b8ee48c190dcedea7aae0f660b205,
embedded only. Eight actual new methods incl16 independently seeded
dense point-by-point oracle cases and exact mask counts, cutoff/late/
future-only, zero, no common, 8 lag cap, 2MiB wire/+1, literal Gregorian
max lag, stale/malformed and dependency marker refusal. Two exact CLI
fixtures. Representative red missing new entrypoint; no upstream retest
credit or host/main/native/registry/deployment assertion.

Run `python3 -I -B fixed_lag_availability.py < falsifier.json` or partial.json,
`python3 -B -m unittest -v test_fixed_lag`.
Claim #1 8269393631, exact #84 parent e02cb904373d0b230e0b9ba7fa4564514d64b95b,
main 93772d21ba373c248f5eb0d4a9db30ab3b859d75.
