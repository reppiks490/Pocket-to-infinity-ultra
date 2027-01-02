# L17-V3-D — all directed path counts and declared mandatory membership

Fixed synthetic offline diagnostic of two valid supplied typed DAGs and
explicit producer-step / typed target pairs. C computes shortest-path
multiplicity and mandatory shortest nodes/edges. D measures all directed
paths, including longer detours, without expanding paths in production.
Mandatory means every graph-declared directed path for this pair, not causal
necessity, source truth, actual execution, required work, ranking, graph
change, invalidation, or permission to perform an action.

Input exact {shortest, shortest_sha256}. shortest is original C request
with two supplied DAGs, exact distinct pairs, actual descendant B and
ancestry A receipt digests. shortest_sha256 is full original C report
canonical ASCII JSON sorted compact/no terminal LF. Recompute actual C
and C's complete actual B/A and original DAG validation; digest exact and
all original caps apply. No supplied external path/count table accepted.

Independently reconstruct typed directed adjacency and explicit edges,
Kahn topological order (exact typed nodes, same lexical step/dataset ID
distinct). Verify every declared edge topologically ordered and all nodes
processed. For each pair separately, forward DP counts all directed path
prefixes from producer; reverse DP counts all suffixes to target; exact
prefix[target] equals suffix[producer]. For node u on some path, through
count = prefix[u]*suffix[u]; for edge u→v, prefix[u]*suffix[v]. DAG property
ensures the products enumerate unique path decompositions without cycles.
All positive through counts <= total; each intermediate node's incoming
and outgoing through counts equal its own through count, endpoint bounds
reconciled, no shortest-layer conservation assumed for different lengths.
Unweighted shortest count from actual C <= total; every C on-shortest node
and edge also occurs on some all-path candidate, exact C role and through
counts bounded by all-path through counts. All-path mandatory sets are
subsets of actual C shortest mandatory sets. Explicit shortest-only
mandatory difference, no assumption that shortest witnesses exhaust paths.
Output includes empty arrays/zero counts for absent or unreachable pairs,
explicit status (both absent, producer absent, target absent, unreachable,
reachable) checked against actual C. Counts are exact canonical decimal
strings, signed delta strings, physical graph claims hashes not verified
content. Original C shortest witness SHA/distance/change flags preserved;
no full directed path list output.

Falsifier: p emits A,B; before q consumes A and emits T, shortest
p→A→q→T length3, count1, A mandatory. After add r that consumes B and emits
C and q also consumes C. Same shortest path/distance and shortest count1,
forward/reverse witness digest unchanged; all paths count2, A and its
incident path edges cease mandatory across all paths, still mandatory
shortest. No actual data or graph mutation. Separate unreachable fixture.

Inherited caps 64 total typed nodes/128 edges per graph, at most 8 pairs,
524288 wire bytes, 1048576 output bytes incl LF; strict UTF8 duplicate key
and numeric token refusal, invalid graph exit2 INVALID_GRAPH; other shape/
digest/cap refusal exit2 INVALID_INPUT, no partial stdout. Python integer
arithmetic, no path count float; 14 two-branch DAG levels exact 16384 paths,
small independent DFS oracle only in tests.

Four literal exact source SHA+length verified before activating held C bytes,
C/B/A independently verify their own literal nested dependencies and compile
held reviewed bytes. Benign tamper markers refused for all four before
activation, no caller-selected imports, code or arbitrary path, no module
cache use. Trusted runtime/stdlib/OS required; not hostile-filesystem or
concurrent tamper defense. No native/registry/deploy/execute.

11 new test methods, 100 independent seeded graph-pair exhaustive
small direct path enumerations checking exact per-node/edge counts,
typed collision/permutation, unreachable/absent, equal shortest/all, 16384
paths, 65-node refusal, stale/transport, four benign dependency markers.
Two fixed actual new CLI fixtures. Repeated exact C 13 methods/2 CLI
fixtures separately, no extra new credit. Test-first missing source red.
Claim #1 8256316920; #146 exact parent e21ccd86d7bda7db37b6400f313b1c4df6e1b0c3.

Replay:
```sh
sha256sum -c portable_lattice/l17/all-path-necessity/SHA256SUMS
python -B portable_lattice/l17/all-path-necessity/test_all_path.py
python -I -B portable_lattice/l17/all-path-necessity/all_path.py < portable_lattice/l17/all-path-necessity/example.detour.json | cmp - portable_lattice/l17/all-path-necessity/example.detour.expected.json
python -I -B portable_lattice/l17/all-path-necessity/all_path.py < portable_lattice/l17/all-path-necessity/example.unreachable.json | cmp - portable_lattice/l17/all-path-necessity/example.unreachable.expected.json
python -B portable_lattice/l17/shortest-redundancy/test_shortest.py
```
