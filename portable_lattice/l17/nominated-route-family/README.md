# L17-V4-B · Nominated syntactic route-family validation

V4-A proves a mathematical maximum internally dataset-disjoint path
count under supplied relation evidence, without selecting paths. This
fixed consumer verifies a family explicitly nominated by the caller
against the same actual G/B receipt. Counting two nominations is not
a disjointness proof; no selected subset, recommended route, graph
mutation, real lineage, trust, execution, operational resilience or
scheduling/dispatch. Original step IDs can be shared even for disjoint
dataset routes.

Input exact {bottleneck_request,bottleneck_receipt_sha256,routes}.
bottleneck_request is original L17-V4-A with exact G relationship_request
and full receipt digest. Pins are complete canonical compact sorted
ASCII-escaped JSON SHA-256 excluding final LF. Actually invoke fixed B
and G CLIs on exact immutable sources using private staged copies of
four same-buffer length/SHA verified runtime files. No user-selected
path/executable/dispatch. Trusted runtime/host; not a sandbox.
Original G validates explicit graph, exact declared row digests, actual
FK receipts, exact syntactic transition status and full path counts.
B validates exact maximum under checked-pass and no-checked-failure
(includes unknown) masks. Independently rebuild all declared transition
triples and exact equality to G status map.

routes is an ordered list of 1–8 caller-nominated routes, each a list
of 1–31 objects exactly {parent_dataset_id,step_id,child_dataset_id}.
Require same exact declared source/target as G/B, every transition is
declared, all consecutive datasets identical at their seam, no repeated
dataset along a route, complete target endpoint, no duplicate route
sequence. Malformed/unknown/disconnected route refuses, not a suggested
repair. No traversal or exploration of un-nominated paths in this
consumer; B computes the mathematical reference maximum.
Per-route anonymous caller ordinal (zero-based), transition count,
checked-pass/checked-fail/unreviewed counts and the exact four G evidence
classes via OR of failure and unknown. No route IDs, payload or edge list
output. Per-class nominated route count cannot exceed G complete class
path count. G's clean empty-child remains unreviewed.

For all nominated routes, checked-pass-only subset and no-checked-failure
subset (pass + unreviewed), exact pair counts: shared internal dataset,
shared exact transition, shared original step separately, and conflict
if internal dataset or transition shared. Source/target may be shared,
but direct path transition unit capacity; duplicate routes refuse.
Original step sharing is explicitly not a dataset conflict and not
independent execution. No subset selected or trimmed to attain a
maximum. For each qualifying subset, if all nominated routes disjoint,
compare actual B maximum: exact shortfall and attainment. If they
overlap, BOTH shortfall and attainment null (no proof by count alone).
Empty qualifying subset mathematical zero witness may equal exact max0,
explicit has_nominated_routes=false; no actual passing route implied.
Counts and digests may disclose information, synthetic/public-safe only.

Falsifier: valid one graph with three paths R→A→C→T, R→B→C→T,
R→D→T. All seven explicit relation triples pass. Maximum2.
Two first nominated paths count2 but conflict at C and its outgoing
transition, attainment withheld. First and third count2 are
internally dataset-disjoint, attain exact maximum2; they still share
original steps p/r. Same original graph and B/G receipts, different
nominated family only. Other controls one route shortfall, unknown and
failure mixed, direct route and zero qualifying, malformed/cyclic seam/
duplicate path, stale receipt, strict wire, benign changed source.
Ten new actual methods, six independent tiny seeded route-family
typed FK/pairwise set-intersection controls within one method, actual
eight-route bound and 31-transition longest valid path on 32 datasets.
Two new exact CLI fixtures. Upstream G/B methods not recredited.

Caps: 32 datasets/32 steps, ≤128 declared edges and ≤128 transitions,
original G 16 row arrays/128 total rows/8 checks, 524288 nested request
bytes; wrapper ≤1048576 wire, output≤262144, each fixed local CLI timeout
60s. Strict malformed UTF8, duplicate key, nonfinite, source drift or
receipt mismatch fails closed, exit2 sanitized stderr/no stdout.
Valid overlapping family or zero qualifying result exit0, no claim
of actual failure or repair. No source truth, registry/native/merge/
deployment.

From clean extraction:
    P=portable_lattice/l17/nominated-route-family
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_routes.py"
    python3 -I -B "$P/routes.py" < "$P/example.conflict.json" | cmp - "$P/example.conflict.expected.json"
    python3 -I -B "$P/routes.py" < "$P/example.attainment.json" | cmp - "$P/example.attainment.expected.json"

Origin #146 3ac39bc37bc0ff7886a8b55da04bd36902998d9e; original reviewed
source dependencies embedded only in ZIP; no loose overwrite.
