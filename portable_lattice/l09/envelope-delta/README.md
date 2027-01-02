# L09 V3-B: exact independent capacity-envelope scenario delta

Fixed offline comparison of two actual recomputed L09-V3-A declared
capacity envelopes with identical half-open signed integer windows and
explicit identical caller duration and demand units. Synthetic supplied
scenarios only; no actual measurement, allocation, dispatch, optimization,
source truth/completeness, live data, registry, native runtime or deployment.

Run from verified standalone archive root:

```sh
python -B -m portable_lattice.l09.envelope-delta.envelope_delta < portable_lattice/l09/envelope-delta/example.json
python -B -m unittest -v portable_lattice.l09.envelope-delta.test_delta
```

Exact top-level keys `before` and `after`. Each wrapper has exact keys
`units` (object exactly `duration`, `demand`: caller literal nonblank
labels, <=128 UTF-8 bytes, no Cc/Cf/Cs/Zl/Zp controls), `request`
(exact original A window/intervals/schedule envelope), `binding_sha256`
(SHA256 canonical JSON with exactly units and request), `receipt_sha256`
(SHA256 of actual original A result). Canonical sorted compact JSON,
ensure_ascii=true, no nonfinite numbers, no terminal LF. Recompute each
exact A result, verify wrapper binding and receipt and require literal
same two units and same window. No implicit unit conversion. Weighted
demand and capacity use declared demand units; integrated unit-time is
demand units × duration units. Hashes bind supplied content, not identity
or source authenticity.

Original A validates every supplied interval/spans/weights, clipping
and zero-weight accounting. Refine exact common boundaries by walking
both ordered A segment covers; end/start simultaneous semantics retained
with no extrapolation. Per-cell before/after status (guaranteed overload,
possible-only overload, no overload possible, unknown), capacity bounds
and weighted load. 4x4 exact transition duration matrix. Unknown schedule
coverage separately classified: both known; before known/after unknown;
before unknown/after known; both unknown. No unknown capacity treated as
zero or silently dropped. Supplied demand remains known independently of
capacity; exact signed demand delta for each coverage partition.

On **both-known** coverage only, compare capacity/deficit/unused individual
intervals, after minus before:
- each scenario's deficit bounds = [max(0,D-U)t,max(0,D-L)t]
- unused bounds = [max(0,L-D)t,max(0,U-D)t]
- difference for any bound pair = [after_min-before_max, after_max-before_min]

Sum exact endpoints across refined known-known cells. These endpoints
are sharp under independent within-span capacity bounds and **independent
before/after scenario capacities**, with explicit lower/upper endpoint
choices as mathematical witnesses. Even identical uncertain scenario
inputs can yield nonzero difference range under the independence assumption.
Do not infer same realized capacities or correlations, nor jointly
attainable combinations of deficit/unused/capacity extrema. Degenerate
equal point capacities with unchanged demand yield exact zero. If no
known-known duration then bounds are null, not invented zero. Its demand
delta is the exact empty-domain sum zero, not a capacity conclusion.
For cells with either unknown capacity, capacity/deficit/unused
differences are null; supplied demand delta remains exact.
All integrated quantities including signed differences serialized as
decimal integer strings; durations remain caller integer units.

Conservation: refined segments/matrix/coverage partition full window;
before and after marginal statuses and known durations match actual A;
known/unknown demand marginal conservation and total demand match A;
aggregate known-known difference endpoints equal respective independently
summed scenario endpoints. Exact witness cells retained, bounded.
No source capacity or allocation execution.

Limits: original A 1 MiB raw/canonical each, 2,000 demands and capacity
spans each, signed 32-bit endpoints, bounded nonnegative integer
weights/capacity, output 8 MiB. New 3 MiB outer raw/canonical JSON,
4096 common refined segments, 8 MiB result. Strict UTF-8, duplicate keys,
float/exponent/nonfinite/negative-zero outer tokens refused. Bad
digest/units/window/input, excess limits refuse exit2 sanitized stderr
JSON, no partial output; valid unknown and overload diagnostics exit0.

Literal exact A and root sibling source paths preflight size/SHA and no
symlink before any activation. Compile the same verified A bytes;
original A independently verifies and compiles its exact pinned root.
No arbitrary input-selected module, path lookup or cache. This is not a
sandbox for a hostile interpreter/stdlib or concurrent filesystem edits.
Disposable same-length/oversize/missing root and altered/missing A source
refuse, exact closure accepts; no benign tamper marker executes.
No external data/provider/network/credentials/install/registry/deployment.

Tests include 80 seeded independent integer-time/Fraction exhaustive
capacity assignment cases, actual common refinement oversize refusal,
extreme signed integer/decimal unit-time, same uncertainty independent
scenario vs exact identical fixed capacity, unknown and zero-window,
simultaneous touching intervals, exact 3 MiB wire/output cap, both unit
label mismatch and digests, actual separate original A CLI receipt
comparisons, exact fixed synthetic fixture replay.
