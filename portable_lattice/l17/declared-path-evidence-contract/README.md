# L17 V4-G — declared-path evidence contract
Fixed synthetic offline report over actual original L17-G declared
relationship-path audit. Caller explicit contract for syntactic declared
source-to-target path coverage, not actual lineage, source reliability,
trust, inferred dependency, recommended/selected route, permission,
invalidation, graph modification, execution, dispatch or operational action.

Input exactly {graph_request,graph_receipt_sha256,nominations,
min_all_checked_pass_fraction,min_any_nominated_checked_pass_fraction}.
Unchanged original G request and actual entire canonical compact sorted
ASCII JSON G report SHA256 excluding LF. Nomination 1..4 distinct exact
{parent_dataset_id,step_id,child_dataset_id,min_traversal_fraction}.
Transition must literally exist in supplied graph; can be known checked
pass/fail or unreviewed and may be off nominated source-to-target paths.
No inferred edge or alternative nomination. Fraction exact
{numerator,denominator}, bounded integers 0<=num<=den<=1e9 and den>0;
individual nomination minimum strictly positive, avoiding vacuous off-route
coverage. Global all-pass and any-named minimum may be zero. Original G
bounds 32 datasets/32 steps/128 edges/128 syntactic transitions, up to
16 row arrays/128 total rows/8 checks; G canonical <=524288B, outer raw and
canonical <=1MiB. Duplicate JSON keys and malformed UTF8/nonfinite refuse;
outer integer lexical <=17 and -0 refused, reals <=512 chars, original G
scalar contract retained. Error status2, sanitized stderr, no stdout.

Three literal immutable reviewed source sizes/SHA preflight before any
activation; compile same checked G source bytes, G's original fixed
root DAG/FK source gate retained. Exact original FK from its origin PR,
source refs/blobs/SHA in SOURCE_PINS. Trusted OS/interpreter/stdlib,
not hostile runtime sandbox. Actual G audit API recomputed, full caller
receipt and G input digest checked. Validate exact declared transition set
and actual G status of each. Reconstruct compressed directed dataset
transition adjacency preserving exact step identity, deterministic Kahn
order, independent forward/reverse path counts with traversal terminating
at the caller target. Joint dynamic programming over at most 16 nominated
membership masks ×4 full-path evidence classes=64 states per dataset.
No path list or production path expansion. Exact per-nomination structural
support checked by both membership DP and prefix(parent)×suffix(child).
Actual G total + full 4-class path partition verified byte-exact decimal
count equality. Everything expressed in bounded exact integer counts,
no probabilistic weights; output count/fraction components decimal strings.

Three evidence clauses use ALL syntactic declared paths denominator.
**Full all-checked-pass** lower = actual all_checked_pass; structural
evidence ceiling = lower + unreviewed_only, excluding any path known failed
even if also unreviewed. **Named individual** actual known passing support
= structural path count if checked_pass, else zero; evidence ceiling
= structural count if pass or unreviewed, zero if checked_fail. A named
passing transition off the declared source→target paths has support zero,
not a passing coverage obligation. **Any nominated check** lower = paths
with at least one actual passing named transition; ceiling adds paths
with any named unreviewed and no named pass, without double counting
overlapping paths. These are distinct from full path pass: a path with an
individual passing check may fail an unrelated check. A ceiling is only
a conservative not-yet-excluded support bound, not actual attainable
passing evidence, assignment, prediction, confidence or validity.

Exact cross products classify caller minimum met if lower meets threshold;
not_met if even evidence ceiling does not meet; otherwise withheld.
No declared path (zero denominator) means every clause withheld including
zero threshold, fractions null, explicit no_declared_path. With nonzero
denominator structural off-route zero is defined, not unknown. Overall
not_met if any definite clause misses; else withheld if any unresolved,
else met. Never authority/action approval. Output only request/actual G
hash, anonymous path-count partitions, named ordinal and check status,
exact evidence fractions and flags; no actual dataset/step IDs, row keys,
values or path lists. Digests may be guessable; synthetic non-sensitive
qualification only.

Falsifier one unreviewed-only path gives all-pass lower0/ceiling1 and
threshold1 withheld, known failed gives lower0/ceiling0 not_met; all
checked pass gives met. Passing check off requested route has support0
despite a valid G receipt. A known failing+unreviewed full path excluded
from all-pass ceiling even if a nominated unreviewed transition is present.
Shared upstream transition supports two branches, separate downstream
nominations support exact union. Explicit overlapping shared upstream and
downstream nominations have structural support 2+1 but union exactly 2;
for upstream unreviewed and downstream passing, individual ceilings 2+1
but any-nominated known 1 and ceiling 2. No duplicate count. Exact dependency
mismatch error checked on all three valid marker controls. Independent tiny
path enumeration and Fraction clause decision oracle on ten seeded valid
DAGs, actual 4096-path layered DAG with exact mathematical count without
expanding paths in this boundary test, no path, malformed pins/nomination/
threshold, three valid-request benign marker dependency refusals. Nine
new test methods; five exact CLI fixtures, no upstream method credit.

Replay:
    P=portable_lattice/l17/declared-path-evidence-contract
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_contract.py"
    for x in unknown-withheld failed-not-met passed-met off-route no-path; do
        python3 -I -B "$P/path_contract.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, exact #146 parent e6d93d2f94cbf36e4bcd462b44d53858020c2a7e,
observed main 710361b894f50d426c646366cabd4a843964ac76. No public claim/write,
held source, network/provider, install, native/registry/merge/deployment.
