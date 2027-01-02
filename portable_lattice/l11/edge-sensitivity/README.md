# L11-V3-B — independent hypothetical edge omission sensitivity

L11-V3-A compares two supplied dependency graphs under one fixed record
and partition config, derives components and verifies prospective assignments.
This B tool answers a narrower distinct question: for each explicitly
nominated dependency edge, how would independently omitting only that
edge change connectivity and prospective assignment, compared with the
same original supplied baseline? No actual removal, recommendation,
edge prioritization, optimization, inferred relationships, model training,
sampling, independence verification or automated mutation.

Exact input keys records (original L11 record_id/group_id), salt (explicit
nonsecret), partitions (partition/positive integer weight), edges (undirected
left/right), nominated_edges (same edge format). Each edge must be an
existing declared non-self-loop edge with both endpoints present in the
supplied record group inventory. Nominations unique irrespective of
orientation; ≤16; empty allowed. No external legacy assignment input;
actual A derives the original group baseline, not an installed partition.
Original graph/config limits and validation inherited A: ≤256 groups,
2000 records, 2048 edges, 8 partitions, original 1..1,000,000 positive
integer weights, bounded nonblank IDs/salt, no duplicate group edge or
record ID, cycles valid, empty records/graph valid. Strict UTF8 JSON,
duplicate keys and noninteger numeric tokens refused, 4MiB raw, 8MiB output
excluding newline. API structural limits apply. Invalid input exits 2,
fixed JSON stderr and no stdout. No silent truncation.

Actual pinned A.audit validates baseline using same input graph both sides.
For each nominated edge separately it replays actual A.audit with original
edges_before and exactly one edge omitted from edges_after. No cumulative
omission across scenarios. Actual A baseline canonical report must match
each call, original group manifest hash must match, exact removed edge
and no addition/merge required. This report preserves canonical A receipt
digest for each scenario, not a claim about installed assignments.

A separate forward undirected BFS on the original adjacency, skipping the
nominated edge, classifies bridge/nonbridge. Nonbridge: exact shortest
alternate path endpoints included, lexical sorted-neighbor tie break,
distance in edges; requires no split, unchanged component count and
component IDs/partition assignments. Bridge: no alternate path; exact
two disjoint BFS-reachable fragment member sets conserve original affected
component, verified against actual A split witnesses and component IDs.
Groups outside affected component must have unchanged component IDs and
partitions. For each fragment show exact sorted members, group count,
record count and prospective partition. For each changed original group
show before/after component IDs and partitions, group record count,
partition_changed. Distinguish changed-component group/record counts
from actually different **prospective** partition label count and same-label
component change count. Record-level actual A reported prospective changes
cross-checked exactly. No identified individual, actual assignment or
statistical claim; IDs/hashes can be sensitive, synthetic/non-sensitive only.

Exact fixture triangle a-b-c-a plus bridge c-d, isolated e, one configured
partition A. Omitting a-b is nonbridge with alternate shortest a-c-b;
component IDs and partitions unchanged. Omitting c-d is bridge with two
fragments [a,b,c] and [d], four changed component group identities and seven
records affected, zero group/record prospective partition changes; same
partition label does not erase dependency fragility. Each scenario begins
from original graph, triangle three independent omissions remain nonbridge.

Dependency gate: exact source paths under original #137
bce68f28956c4c1c13c67cd8092b5e44bde22c57 A package source ZIP SHA256
a1335ce77d1cd4012ef83d43f3561c880d73e44cde4271fea859ad8fcdf6f0f2
(verified immutable remote extraction). A dependency_locked.py Git blob
d320572f611d65b9b579e4641a94db327e4c1ce7, 9128 bytes SHA256
8c9da8b639fce310faf91f329618743efe884819455827c67b1ba34d9479f0b9;
root group_split.py blob fa8d037f796e531ac288fb28c2f1791a4aa9b61a,
5953 bytes SHA256 3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59.
Both literal source length/hash checks before A same-buffer activation;
A's own fixed loader independently rechecks and compiles its original root
source buffer, not import path/package cache. No input-selected source.
Trusted entrypoint/interpreter/stdlib/OS required; not a sandbox. Dependency
files embedded ZIP only, no loose original publication modifications.

Eight actual test methods including 100 independent generated graph cases
(up to three nominations each), BFS level/path enumeration and exact
independent SHA256 weighted-bucket computation, bridge same-partition
falsifier, cycle alternate witness, repeated independent triangle omissions,
orientation/order invariance, malformed/unknown/duplicate rejection and
empty/isolated cases. Actual limits 256/257 groups, 16/17 nominations,
2048/2049 edges, 2000/2001 records, 4MiB/+1 raw. Two benign modified source
markers refused before activation. Representative red before CLI existed;
red transcript path strings sanitized only. Clean extraction:

    sha256sum -c SHA256SUMS
    python3 -I -B portable_lattice/l11/edge-sensitivity/edge_sensitivity.py < portable_lattice/l11/edge-sensitivity/example.json | cmp - portable_lattice/l11/edge-sensitivity/example.expected.json
    (cd portable_lattice/l11/edge-sensitivity && python3 -B -m unittest -v test_sensitivity.py)

Claim #1 comment 8254696990, observed main
68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9.
No full-repo suite, integration, registry/native, live data, deploy or
actual record assignment/edge change.
