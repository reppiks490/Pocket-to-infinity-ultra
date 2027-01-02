# L17-V4-H — declared path evidence progression

Fixed synthetic offline comparison of two independently supplied
G4 declared-path evidence contracts over exactly the same literal
declared syntactic graph topology. Not actual graph execution, lineage,
routing choice, source truth/reliability, inferred physical continuity,
authenticity, graph update, permission, recommended repair or action.

Exact request {before,after}, each {request,stdout_sha256}. Original
G4 request with exact original G report SHA256 excluding LF; caller
outer G4 pin is actual complete canonical sorted ASCII stdout SHA256
including LF. Require identical nomination tuples, literal ordering
and threshold fractions via canonical equality. Require same declared
dataset IDs/kinds and step IDs/input-output dataset references
(inventory ordering irrelevant), same distinct source/target endpoints
and row-digest domain. Each snapshot has independent supplied row
arrays/dataset digest labels and actual explicit FK check receipts.
Where both snapshots explicitly check the same transition, require
same literal ordered parent/child key definitions. A check can be
added/removed; actual shared row content can differ. No inferred
physical persistence, source identity or chronology from static IDs
or matched topology. Out-of-domain topology/nomination/policy/key
redefinition refuses even if actual independent G4 receipts are valid.

Four literal reviewed runtime source buffers checked length/SHA before
activation, same held bytes staged privately, fixed G4 twice and
actual original G twice (-I -B). Actual G4 validates original G with
fixed original DAG/FK gate; independent actual G calls verify exact
declared transition statuses and caller pin. Check complete G4 actual
stdout, request and original G report hashes, G actual input digest,
same endpoints/domain and all negative scope flags. Verify staged
source bytes unchanged. No caller code/path, dispatch, unknown source,
network/install or actual data.

Independent deterministic Kahn traversal of common typed step transition
DAG, distinct compressed transition triples preserved; traversal ends
at declared target. Forward and reverse counts agree on total path
denominator and each structural nominated transition support. Joint
bounded dynamic program has at most16 nomination membership masks ×4
before full-path evidence classes ×4 after classes =256 states/dataset,
exact integer counts; no production path enumeration or path lists.
Verify every side's actual G4 anonymous path-mask/evidence-class
partition and full path counts, each individual nomination structural
count/fraction and checked status, actual lower/evidence ceilings,
threshold disposition and overall disposition. Independent aggregation
of actual G status under common declared mathematical path universe.

Each clause (all_checked_pass, any_nominated_check, ordered original
individual nominations) classifies common syntactic paths into
known, possible_only and excluded. Full paths with actual failure
excluded (even failure+unreviewed), all passing known, unreviewed-only
possible_only. Individual nomination path not traversing that transition
excluded relative to named obligation, not a claim of path failure;
passing nominated path known, unreviewed nominated possible-only,
checked fail excluded. Any nominated path known if any passing named
transition, possible-only if any named unreviewed and no named pass,
otherwise excluded. Named overlap never double counted; named pass
can still coexist with unrelated full path failure.

Anonymous 3×3 support transition matrix per clause; known count and
evidence ceiling count/fraction before/after and signed deltas on the
same total declared path denominator, all decimal exact counts or
reduced rational numerator/denominator strings. Zero paths means
zero counts, all fractions/deltas null, both clause states withheld
even zero threshold. Full-path 4×4 evidence-class transition matrix
also conserved. Definite met→not_met regression and not_met→met
recovery distinguished from becoming withheld or newly met/not_met;
stable states explicit. Possible-only is conservative not-yet-excluded
evidence, not actual attainability/probability or selected route.
All status changes are mathematical evidence labels on caller's
static declared topology, not operational fact or causal inference.
Output only anonymous counts, clause/nomination ordinals, flags and
input/receipt digests; no actual path list, dataset/step IDs, raw keys,
rows, source content or selected routes. Digests not authenticity or
privacy guarantees, synthetic only.

Falsifier valid diamond (one producer per generated dataset, joins via
declared multi-input step), identical full pass count1 and fail count1
and known/ceiling fraction1/2, while one known→excluded and one
excluded→known path in common syntactic universe. Checked→unreviewed
becomes withheld; unreviewed→pass newly met; shared nominated upstream
and downstream coverage union counts once. Explicit off-route
nomination structural zero, zero declared paths/null, accepted
inventory reorder and rejected genuinely rebound changed shared key
definition, five seeded tiny direct path-enumeration oracle cases
(test only), actual 4096 paths count without enumeration at boundary,
malformed/stale/changed policy and all four valid-input benign pin
tamper refusal. Eight actual new methods/four exact CLI fixtures.
Test-first initial synthetic graph needed one-producer correction,
then missing entrypoint red; green and expanded tests, no upstream
test credit.

Original G4 ≤1MiB, original G ≤524288 bytes, 32 datasets/32 steps,
128 edges/transitions, ≤16 row arrays/128 total bound rows, 8 checks,
1..4 nominations. Outer raw/canonical ≤2MiB+4096, output ≤256KiB,
actual stdout ≤256KiB, bounded180s each fixed producer; original
nested deadlines. Strict UTF8, duplicate keys, finite real tokens
≤512 lexical chars, integer lexical ≤17 and -0 refused, original
exact upstream grammar. Malformed or mismatched scope/pin static
stderr exit2, no partial stdout. Trusted interpreter/OS/stdlib,
not hostile sandbox. No external providers, installations, live data,
credentials, native/registry, merge/deployment/adoption.

Exact #146 7f826f29f66f4d1fef6b566c3158f88413363b4f and #123
189fa53491d57b618724120584534d0039f5c7aa (original FK bytes).
SOURCE_PINS lists exact direct immutable byte/Git/SHA refs, embedded
dependencies only. Integration lead retains review/admission.

Replay:
    P=portable_lattice/l17/declared-path-evidence-progression
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_progression.py" -v
    for n in equal-bounds-turnover newly-met became-withheld no-path; do
      python -I -B "$P/progression.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
