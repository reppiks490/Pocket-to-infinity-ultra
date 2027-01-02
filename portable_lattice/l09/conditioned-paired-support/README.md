# L09-V3-G — conditioned paired local support

Fixed offline synthetic finite pair mathematics, not a capacity optimizer.
C enumerates one explicit coupled model, D its local exposure, E its
contiguous known runs, and F two explicitly paired models. G actually
recomputes F, including all nested source checks, and admits only an
explicit caller condition over the already supplied compatible pairs.
No modified capacity, allocation, selection, recommendation, probability,
actual resource dispatch, live input or provider truth.

Exact request keys: paired_request (complete F input), paired_receipt_sha256
(SHA256 of actual F canonical compact sorted ASCII JSON without LF),
condition, subintervals. Condition exact six canonical decimal-string
nonnegative bounds (1..30 digits, no leading zeros): left_common_deficit_min
and _max, right_common_deficit_min and _max, both_overload_duration_min
and _max. Inclusive conjunction on actual F common-known global quantities.
No-common-known pair has unavailable metrics, not zero, and cannot qualify.
Distinct availability no_compatible_pairs, no_common_known_coverage,
no_qualified_pairs, available. Counts partition compatible pairs into
qualified, unavailable common metrics, and condition-failed.

Subintervals 1..16 exact {id,start,end} records, unique nonblank explicit
labels (128 codepoints, no surrogates), positive half-open nonoverlapping
inside original literal window, may leave uncovered gaps. No hidden
assumption for omitted subintervals. Original schedule/demand and
nominated boundaries produce elementary cells independently, not dense
second expansion. Enumerate original explicit finite domain products and
internal equal/budget rule conjunctions and F pair links independently.
Exact full joint count parity with actual F including left/right global
metrics, common status durations, separate common deficits, both-overload
run geometry, candidate/compatible counts and coverage before filtering.
No vectors output or selected hypothetical pair.

For each subinterval, both-known vs withheld duration reported separately.
Each elementary cell gives exact pair counts in both-overload, left-only,
right-only, neither-overload for unconditional compatible set and condition
qualified set; both-overload support guaranteed/possible/never only when
known and the respective set nonempty, explicit unknown/empty otherwise.
Distributions on entire nominated span preserve joint four durations and
respective deficits (left/right and their values during both-overload),
integer arithmetic and pair count multiplicities. No-known span's
distribution metrics null, not zero. Counts are finite hypothetical pair
membership, not probability or statistical inference, and do not indicate
which pair to choose. Unit-time strings remain exact over JS-safe range.

Falsifiers: same two-span load-one, capacity 0/2 and total capacity-time
2 on both sides, explicit equal ordinal links. Both compatible pairs have
same common deficit 1 and both-time 1 yet opposite local overload placement.
Each span has one both-overload and one neither, not guaranteed by equal
global totals. Same one-span F receipt with condition left common deficit
exact1 vs exact0 isolates both-overload vs neither without changing
unconditional F. Three exact fixtures.

Caps: original F/E/D/C/A input, finite domain and 4096 pair caps; G 3MiB
raw/canonical input, 8MiB output including LF, <=16 spans, candidate
pair-cell product <=2,000,000, output cap refusal rather than truncation.
Exact original signed32 endpoints and finite capacities; no JSON floating
tokens/duplicate keys/invalid UTF8. Strict stale receipts/domain/overlap
and malformed bounds refusal. All six literal exact reviewed source
lengths/hashes preflight before same-buffer F activation, nested fixed
upstream loaders reverify. Trusted interpreter, stdlib, OS required,
not a hostile runtime sandbox. Dependencies embedded unchanged ZIP only.

Eight new methods incl eight independent seeded tiny dense integer-grid
pair/cell/local joint distribution oracle cases, both falsifiers, unknown
and no compatible/qualified, exact 4096 pair cap, signed32 extreme with
unit-time >2^53, duplicate/bad bounds, 3MiB+1 raw, benign dependency marker
control. Test-first red: missing new entrypoint. No upstream retest credit.
Run `python3 -I -B conditioned_support.py < overloaded.json` and
`python3 -B -m unittest -v test_conditioned`.

Exact F source ZIP fdbbc58fe4c6cb4ea2b921cb492dc9cb132b0f6abb47164afbb9b0ffe2644a7b,
#125 parent bd5c0b1c55ce9db7a8d674c388942183aae527f1,
main 4621cbe6a8ea23f735aaae3d8e8162be40285c66,
claim8257506812. No main/native/registry/host/deploy claim.
