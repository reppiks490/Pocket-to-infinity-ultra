# L06-V3-H — explicit paired Boolean outcome denominator audit

Same supplied ordinary-data snapshot, two caller-nominated analyses,
separate complete-case sample denominators and an explicit common
complete-case denominator. Useful for distinguishing apparent descriptive
outcome-rate differences from changes in denominator scope; not a
causal decomposition or validity guarantee. Prior G compared externally
nominated row correspondence across snapshots, A optimized exact
support/cost and C–F hypothetical availability. This is a narrow direct
ordinary-data denominator handoff to research/report consumers, no
automatic field selection, imputation, statistical inference, population
representation, real eligibility, actual selection or recommendation.

Exact request {frontier_request,frontier_stdout_sha256,analyses}.
frontier_request exact A {required_columns,candidates,strata}; caller digest
actual A sorted compact ASCII JSON stdout including final LF, SHA256
lowercase. Exactly two ordered analyses each {analysis_id,outcome_column,
optional_columns}, distinct nonblank IDs ≤128 UTF8 bytes (ASCII control
characters refused), distinct literal outcome fields from own explicitly
nominated complete fields (A required columns + this optional subset).
Optional subset unique and entirely from A literal candidates. A validates
all data and original domain and complete-case constraints; nominated
subsets need not be feasible or nondominated. No automatic selection.
Every observed value of either outcome field must be a JSON Boolean even
when outside its complete sample; absence and explicit null distinct,
false is valid observed outcome, 0/1/text never coerce to Boolean.
Other supplied fields follow A scalar grammar, including false, zero,
empty text and finite real. No raw outcome or other values output.

Actual exact A recomputed and digest-bound; actual exact root missingness
combined/per stratum recomputed on exact required/candidate column order,
root canonical receipt hashes and entire three-state pattern counts,
column counts reconcile with A. Independently count required completeness
and every actual A reported frontier subset's support. Direct raw-row
complete membership for explicitly nominated left/right and their common
union-of-fields complete denominator; independent actual root pattern
support parity even for dominated/infeasible nominated subsets.
No row matching/inferred identity: both groups are subsets of the same
literal supplied row list, no ordinal or raw value emitted.

Per named stratum only, partition all rows into both/left-only/right-only/
neither complete membership. For each analysis, independently count true/
false and denominator on own, common and exclusive complete subset, own
counts exactly common+exclusive; exact Fraction rate strings reduced,
zero denominator rate null. Separately count outcome absent/null/observed
across all rows; preserve A original minimum-complete status per analysis.
Compute exact signed right-minus-left descriptive difference on own
denominators and common denominator separately; direction equal,
left_higher/right_higher/unavailable. Relationship same_direction,
opposite_direction, tie_change, or unavailable. This is not an estimate
of effect, correction for bias, actual source truth or inferential
comparison. No pooling or silently dropping empty or infeasible strata.
Output literal analysis/field/stratum labels and counts/digests only, not
individual values or records. Digests are reproducibility not privacy or
authenticity.

Falsifier: three rows, one common complete row left=true/right=false,
one left-only left=false, one right-only right=true. Each own rate 1/2
(difference0) while common difference -1. Disjoint own complete samples
can even have rates1 and0 yet common undefined (no denominator).
Separate control own difference +1/3 but common -1, with outcomes included
as candidate fields rather than required, explicitly opposite_direction.
These are descriptive conditional counts, no causal inference or
recommendation which sample to use.

Bounds total ≤256 supplied rows, ≤4 explicit strata, ≤8 candidates,
A inherited 1..32 fields, 128 distinct fields, portable exact integer and
finite real scalar rules, string/key limits, cost/minimum limits.
Raw/canonical wrapper ≤512KiB, own output ≤1MiB, actual A/root stdout
checked ≤8MiB+1 and fixed 30s deadline per invocation, A own bounds.
Strict UTF8, duplicate keys, nonfinite numbers, invalid domains, unknown
nominations, wrong receipt or exact dependency mismatch refuse exit2
static stderr/no stdout. No network, provider, external data, spend,
install, arbitrary dispatch, native/registry, merge/deploy.

Two literal reviewed source paths exact bounded length+SHA before any
activation. Same verified byte buffers staged privately; only fixed
A and root CLI -I -B commands with reduced environment. A nested root
source gate retained. Trusted interpreter/stdlib/OS required, not
hostile-runtime sandbox. Exact deps in ZIP only, no loose replacement.

    P=portable_lattice/l06/paired-outcome-denominators
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_denominators.py"
    python -I -B "$P/denominators.py" < "$P/example-common.json" | cmp - "$P/example-common.expected.json"
    python -I -B "$P/denominators.py" < "$P/example-disjoint.json" | cmp - "$P/example-disjoint.expected.json"

Eight methods, 20 independent seeded direct row-membership/Fraction
controls, two explicit fixture cases, reversal, Boolean noncoercion even
excluded rows, null/absent/false/zero, empty stratum, actual256-row bound
and exact wire cap, two changed/missing source-marker refusals. Initial
missing CLI red; no repeat upstream method credit. Claim #1 8269563389,
#124 exact parent274d666299b00acdb317308bed61b6a348e27932, observed main
754a21b10828fc7c64cb1adfe1b3ad17058b467f. Source only.
