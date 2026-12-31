# L17-V3-F · Ordered waypoint support in declared typed DAGs

C verifies shortest-path multiplicity, D all directed paths and mandatory
declared nodes/edges, and E edge-disjoint mathematical certificates.
These do not establish whether multiple optional caller-named checkpoints
occur together, nor in which caller-declared order. This companion
counts the exact ordered visitation sequences of up to four explicitly
supplied intermediate waypoints over each original declared path pair.
No full path list, graph alteration, ranking, operational resilience,
causal necessity, inferred importance, dispatch, actual execution,
content correctness or source authenticity claim.

From clean source ZIP extraction root (Python standard library):

    P=portable_lattice/l17/waypoint-support
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/waypoint_support.py" < "$P/example.json"
    python3 -I -B "$P/waypoint_support.py" < "$P/example.reverse-order.json"
    python3 -I -B "$P/waypoint_support.py" < "$P/example.unreachable.json"
    python3 -B "$P/test_waypoints.py"

Input exactly {all_path_request,all_path_sha256,waypoints}; all_path_request
is exact D request (shortest,shortest_sha256), containing actual C/B/A
receipt bindings and graphs with explicit producer-step/typed target pairs.
all_path_sha256 is SHA-256 of actual complete D canonical report without
terminal newline. Canonical JSON ASCII-escaped UTF-8 sorted object keys,
compact separators, finite data, same original strict parsing contract.
waypoints array contains one object per exact supplied pair,
{producer_id,target,nodes}. target is exact typed node object {type,id},
nodes is an ordered array of 1–4 distinct explicit typed intermediate
nodes; each must occur in at least one supplied graph and cannot equal
either endpoint. Waypoint node IDs are declared explicitly, not inferred
from data, row values or string similarity. Identical lexical IDs across
step and dataset types remain distinct. Whole graph identity and pair
identity retained; caller waypoint ordinals are zero-based original list
positions. No implicit order, graph or lookup.

Five exact literal source dependencies D/C/B/A/root checked by length
and SHA before activating exact checked D bytes. Nested D/C/B/A
independently check fixed source closure before compile. No caller
paths/import/cache lookup or arbitrary dispatch. Source integrity pinning
not sandbox. Actual D.audit recomputes all earlier C/B/A receipt bindings,
validates graphs and checks complete receipt digest. Independent typed
edge reconstruction from declared input/output references and heap-based
topological sort. For each pair, dynamic programming stores only
counts of path prefixes by ordered visited waypoint ordinal sequence
at each node. Every DAG path visits a node at most once, so no repeated
waypoint ordinal is possible. For 4 waypoints at most
1+4+12+24+24=65 distinct sequence states per node. Stop propagation at
target; counts exactly partition source-to-target paths by visitation
sequence. No full path enumeration in production. Sum of all sequences
must match actual D all_path_count, and each waypoint's summed through
count must match actual D per-node path count (0 if absent or not on
any path). Independent status matches D: both_absent, producer_absent,
target_absent, unreachable, reachable. Present but not on path is
distinct from absent via boolean presence field.

Output: original claims and exact D/input/waypoint-list digests, each
producer/target identity, waypoint count, per-version exact
all_path_count, present flags in caller order, per-waypoint path counts,
positive visitation_sequences giving ordinal subsequences in actual path
visitation order and exact counts, all_waypoints_any_order_count and
all_waypoints_caller_order_count with signed before/after deltas. Empty
sequence means a path visits none; not an empty path. For absent/
unreachable endpoint no sequences, zero counts; no actual loss or
deletion claim. All counts canonical decimal strings, no floating-point
conversion. No full path, edges or unseen source payload returned; IDs,
ordinals/counts and digests may disclose information; synthetic/
public-safe inputs only. Counts mathematical paths, not probabilities
or importance/causality.

Caps inherited: 64 typed nodes/128 edges per graph, ≤8 exact pairs,
1–4 distinct intermediate named waypoints per pair, ≤65 states/node,
524288 combined wire bytes, 1048576 output bytes. Strict duplicate key,
UTF8/numeric token parsing, invalid graph exit2 INVALID_GRAPH, other
malformed/capped/digest/unknown/duplicate waypoint refusal exit2
INVALID_INPUT, empty stdout. Source mismatch refuses, no partial
diagnostic or action. Count computations exact Python integers.

Counterexample before p outputs A,B and q consumes either then emits T:
two paths, A and B each count1, neither mandatory, joint support0.
After p outputs A,C; r consumes A and emits B, q consumes B,C then emits
T: two paths, A and B each count1, one jointly visits A then B and one
visits neither. Ordered support1 in caller A,B, but 0 in caller B,A
while any-order support1. Separate unreachable/absent fixture.
Tests independently enumerate tiny synthetic DAG paths only in tests,
24 seeded pairs, typed ID collision, absent waypoint, unreachable/absent
endpoint, multi-pair validation, 14 binary DAG levels exact 16384 paths
(with 4 named waypoints count1024), malformed/stale receipts, wire and
benign dependency guard. No source mutation, native/registry, deployment
or live operation. Original exact dependencies embedded ZIP only.

Claim #1 8257697592, #146 parent 56150d59632df05d4e40e9e3e205c1e3fef76fe8,
observed main 8f347d2796d88a60ec35e991f1ba9a2014ed6abb.
