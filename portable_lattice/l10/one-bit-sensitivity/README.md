# L10-V3-E — anonymous exact one-bit sensitivity

One fixed explicitly supplied synthetic two-wave model and two ordered
metric threshold groups, actual L10-V3-C receipt. Exact finite sensitivity
to changing exactly one caller-specified hypothetical unknown eligibility
variable from 0 (ineligible) to 1 (eligible), holding all other hypothetical
bits fixed. Unlike D comparing two threshold policies, neither thresholds
nor variable model changes; unlike L12 equality-model overlap, no alternate
coupling is compared by this API. No actual eligibility, assignment,
individual ranking, likelihood, probability, representativeness, population
inference, source truth, completeness or recommendation.

Request exactly {joint_request,joint_stdout_sha256}. joint_request is the
original C {coupled_request,metrics} including actual B receipt hashes in
each of the two distinct metric groups. Caller digest must equal actual C
compact sorted ASCII canonical JSON stdout including final LF; no caller
output numbers trusted. Recompute actual C on all five exact reviewed
literal source files (bounded length/SHA before activation, same held bytes
staged in private temp directory). C's own B/A checks remain fixed. No
unknown code or user-selectable path/command.

Independently enumerate explicit shared IDs as one bit per two-wave shared
unknown; nonshared unknown occurrences each get their own bit. Known
eligible/ineligible fixed; no imputed unreported row. Count per-wave exact
eligible/invited denominators, complete or nonexcluded recorded-response
numerators, exact Fraction rates and changes. Per C each group and each
constraint is undefined unless both wave denominators for that metric
positive, and joint qualification undefined if either group undefined.
Verify every actual C weighted joint vector (numerator/denominator counts,
rate/change, flags, conjunction), full assignment and group/constraint
counts and denominator pattern exactly. No vectors, bits or IDs emitted.

For every variable and every context with that variable zero, inspect the
unique directed edge to that same context with it one. Each edge counted
exactly once, no reverse edge. Shared means both corresponding unknown
wave occurrences change together as declared; occurrence means one only.
No claim that these changes happen in actual data. Report anonymous
aggregate edge count, complete 3x3 joint qualification transition matrix,
each metric group's 3x3 matrix and each constraint's corresponding matrix
in original literal order. Explicit pass/fail/undefined categories with
zero cells retained. Each metric's before, after, and change exact rational
movement counts: increase/decrease/equal if both values defined, otherwise
from_undefined/to_undefined/both_undefined. A single-wave rate can be
defined independently when other wave undefined; its own direction still
counts. Change is undefined if either wave missing denominator. Output
all_edges plus disjoint aggregate shared/occurrence buckets; no per-variable
rankings or identities. Every table sums to edge count, totals equal sum
of buckets, N*2^(N-1) edges (zero if N0). Exact integers are combinatorial
counts, not frequencies/probabilities/weights or decisions.

Falsifier: two shared unknowns, fixed invited eligible complete and none.
Metric1 invited eligible complete before ==1/2, metric2 eligible
nonexcluded recorded response after >=0. Case A unknown A invited complete,
unknown B invited none: exactly two qualifying states, 00 (both ineligible)
and 11 (both eligible), all four one-bit edges change qualification.
Case B same except unknown B explicitly not invited: two qualifying states
00 and 01 (A absent), only two edges change qualification and two preserve
it. These examples show why equal qualifying totals do not determine
sensitivity. Two separate exact CLI fixtures. No actual respondent status
inferred. Zero variable model yields one hypothetical case and zero edges;
undefined denominators distinct from fail, not dropped.

Bounds original C 2 metrics, ≤8 thresholds per group, 2 waves, roster
≤5000, ≤12 explicit unknown bits, ≤4096 cases, ≤24576 directed edges.
Outer raw/canonical ≤1MiB+1024, C request ≤1MiB, own output ≤1MiB.
Original fixed C stdout bound 4MiB+1 and 90-second fixed timeout; nested
original producer limits. Strict UTF8 JSON duplicate keys, numeric tokens
(thresholds supplied as exact strings), false hashes, invalid shape,
unsupported input or source mismatch fail closed exit2 sanitized stderr
and no stdout. No external data/provider, installs, spend, network,
registry/native activation, deployment or merge. Trusted runtime/OS/stdlib,
not a hostile-runtime sandbox. SHA pins prove exact bytes not source truth.

All five original reviewed source files from prior immutable D closure
embedded in deterministic source ZIP only; do not replace loose originals.

From extracted root:
    P=portable_lattice/l10/one-bit-sensitivity
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_sensitivity.py"
    python -I -B "$P/sensitivity.py" < "$P/example.json" | cmp - "$P/example.expected.json"
    python -I -B "$P/sensitivity.py" < "$P/example-adjacent.json" | cmp - "$P/example-adjacent.expected.json"

Eight new methods; 12 independent seeded small per-wave Cartesian
enumeration / explicit shared-equality filter / directed adjacency oracles
plus counterexamples; shared/occurrence, undefined/no-variable, exact
full 12-bit boundary and 1MiB+1024 exact/+1 wire, malformed/tampered inputs
and every five dependency changed/missing preactivation refusal. Two fixed
synthetic CLI fixtures. Repeated upstream calculations not new credit.
Claim #1 8257529688, #138 exact parent da37cc5a5534004a1da556b1f0353f56adfb42ec,
observed main 4621cbe6a8ea23f735aaae3d8e8162be40285c66.
