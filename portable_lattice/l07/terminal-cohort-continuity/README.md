# L07 V4-L — terminal cohort co-membership continuity

Fixed synthetic offline source-only consumer of actual L07-K observed chain
continuity. K returns per-shared-child status/equality histogram. L17-D binds
actual K and whole-table declared route evidence; candidate tools remain
hypothetical when blocked upstream. Neither K's aggregate equality nor the
terminal group-size histogram determines whether the same explicitly
declared children share a terminal on both supplied sides. L asks this
mathematical grouping question only; no inferred identity, selection, join,
remap, cascade, change recommendation, actual persistence or causality.

Input exactly {chain_request,chain_stdout_sha256}, original K full before/
after supplied child/bridge/parent arrays, same ordered lookup and declared
child/bridge/terminal identity fields. Caller lowercase hex SHA256 of actual
K compact canonical ASCII stdout incl LF. Three literal runtime source
files, exact length/SHA preflight all before activation, private staging of
same bytes, only fixed K -I -B CLI reduced environment 120s cap. K itself
recomputes actual A/FK both sides; no caller path, arbitrary dispatch,
external lookup or unknown activation. Trusted interpreter/stdlib/OS/
workspace parents, not a hostile sandbox.

Independently reconstruct exact typed-key hash indexes and actual unique
child→bridge→terminal lookup statuses; explicit complete unique child
identity in each side; null/absent/orphan/ambiguous/blocked distinct; finite
binary64 hex (signed zero), bool/int/real/string literal distinction,
ordered field tuples. Compare K full roster, both actual side status/
identity-availability histograms, canonical A input digests, and entire
shared joint histogram against independent reconstruction. Qualification
requires both matched actual terminal rows and complete/non-null/unique
declared terminal identities **in their full supplied side tables**.
Do not assume a terminal identity valid merely because its lookup key is
unique. Caller-declared identity tuple equality only. No candidate promotion.

Shared comparable population = explicit shared child identities with a
qualified reached terminal identity on BOTH sides. Added, removed,
before-only/after-only availability and both unavailable separately counted.
Whole-side available fan-in histogram and distinct terminal count explicitly
separate from comparable cohort input. Produce before/after fan-in histograms
within comparable population, counts of unchanged/changed terminal identities
under declared literal equality. Build internal exact typed contingency and
verify its row/column and total conservation; no members, typed values,
contingency identity labels or raw tuples emitted. Pair denominator choose(n,2)
for comparable n; anonymous same-terminal co-membership both sides,
before-only, after-only, neither. Compute from choose(count,2) over contingency
and separate margins, independently verify every unordered comparable pair
directly, exact disjoint conservation. Count before cohorts occupying >1
after cohort (split incidence) and after cohorts with >1 before cohort
(merge incidence). These are mathematical observed grouping changes only,
not actual remaps, operation or causal assertion. Empty comparable population
and singleton separately classified, zero co-member pairs among ≥2 distinct.
Hash evidence is not privacy/authentication; synthetic safe inputs only.

Preregistered falsifier: six supplied child IDs, before three pairs A, B, C.
Whole A/B swap versus mix A={a,c}, B={b,e}, C={d,f}: fixed per-child lookup
and bridge identity, actual K same shared histogram of four changed outbound/
terminal identities and two stable. Both have 3 cohorts×2 members. Whole swap
retains three co-member pairs, no split/merge; mixed retains zero, loses3/gains3,
all three before split and after merge. Unavailable fixture removes/adds child
identities, duplicate bridge and null terminal identity, withholds both-side
qualification. Typed composite and signed-real-zero, zero/singleton, 8 seeded
small direct pair controls, actual256 children and 32640 pairs, lexical/stale
pin and three disposable source tamper-marker refusals. 8 distinct new methods
and 3 exact CLI fixtures. Specific preimplementation red missing new entrypoint,
then full suite green; no claim all repository tests.

Bounds outer raw/canonical <=1MiB+4096, K raw/canonical <=1MiB and output
<=1MiB plus original A per-side bounds/maximum 256 rows per table, 64 scalar
fields, key arrays1..16, original safe integer/finite binary64/UTF8 limits.
Maximum 256 comparable children / 32640 unordered distinct pairs. Strict
duplicate JSON keys/nonfinite/malformed receipt/static errors fail exit2/no
stdout. Fixed actual supplied synthetic model only, no live data, external
services, fees, registry/host/native activation, merge or deployment.
Original K/A/FK immutable source #123 9626835820fa6f53dec94f1ea616aa7b3359bf2e,
literal SHA/length in implementation and manifest, archive-only deps.
Local reviewed scope awaiting independent review; no public claim/write.

From clean extraction root:
    P=portable_lattice/l07/terminal-cohort-continuity
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/test_cohort_continuity.py" -v
    for n in whole-swap mixed-cohorts unavailable; do
      python3 -I -B "$P/cohort_continuity.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
