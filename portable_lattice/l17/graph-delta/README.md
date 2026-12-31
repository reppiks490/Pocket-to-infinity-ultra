# L17-V3-A — declared DAG delta and target-specific reverse ancestry

Fixed offline comparison of two explicit complete-as-supplied lineage declarations,
not a graph execution, scheduler, invalidation engine, source integrity proof or file hash
verification. Input exactly before, after, targets. The two graphs each contain datasets
(dataset_id, sha256, kind external/generated) and steps (step_id, inputs, outputs) in
original L17 schema. Targets are distinct typed {type: dataset|step, id: string} nodes,
each present on at least one side. Empty graphs and empty target list supported. A dataset
and step may share identical lexical ID without collision; references interpreted with
their declared roles only.

Both sides must independently pass the exact original L17 integrity audit before comparison.
Invalid references, duplicate producer, generated dataset without producer, external dataset
with producer, cycle etc fail closed (INVALID_GRAPH, exit 2, no stdout). Invalid shape/type,
duplicate JSON key, unknown or duplicate target, and bounds fail closed INVALID_INPUT.
Output preserves canonical original claims SHA256 for both sides; it is invariant to
permutation of datasets, steps, references and target array. No claim hashes are treated
as independently verified source content. Each graph bound 256 datasets and 256 steps,
1024 declared edges, 16 targets total, 512 KiB raw JSON, 50,000 total witness nodes, 4 MiB
output; inherited original ID/reference bounds. No arbitrary input-selected source path.

Node and directed edge additions/removals use exact typed node identities and role-bearing
edge identities. Counts include retained nodes and retained edges (identity unchanged
does not imply metadata unchanged). For common datasets flag digest, kind, and producer
identity changes independently, include before/after claims and producer IDs. For common
steps flag input/output rewiring with exact before/after claims. An unchanged dataset digest
does not suppress producer rewiring. All graph edge counts and topological ordering are
cross-checked against original audits.

For each typed target, run deterministic reverse BFS separately in each valid graph.
Every ancestor other than target has one shortest ancestor→target witness (typed nodes,
edge roles, distance); tie-break sorted reverse neighbors and first discovery, not
all shortest paths. Absent side explicitly tagged absent with empty ancestry; isolated
present target tagged present with empty ancestry. Report ancestor set additions/removals
and common-ancestor shortest witness changes, including same-distance changed path.
No choice of shortest witness asserts actual causal lineage or all possible paths.

Exact fixture: diamond x→same→a→join→out, x→b (step)→b (dataset)→join→out. Before/after
replacement producer "same"→"replacement" of common a retains a digest; b changes digest.
Remove isolated, add new; typed dataset "same" persists independently of step "same".
Result: nodes added2 removed2 retained7, edges added2 removed2 retained5, two common
dataset metadata changes, 44 total witness nodes across five targets. Exact shortest
path to out changes although distance remains four. Step and dataset collision preserved.

20 actual methods / one fixed CLI fixture, 80 independent seeded graph-pair forward BFS
oracle cases; tests independently compare directed edge/node delta, ancestors, shortest
distances and every witness edge/role. Diamond deterministic tie, unchanged digest rewired
producer, kind change, isolated/missing and typed same lexical ID, cycle/orphan/multiple
producer/refusal, permutation, empty, 256-node and 1024-edge boundaries, target cap,
dependency tamper and disposable benign timestamp-valid cache marker. Four representative
tests red before CLI existed; test-only newline escape corrected in marker fixture, full
suite green; no full-project TDD claim. Controls not extra methods.

From clean extracted source capsule:
  sha256sum -c portable_lattice/l17/graph-delta/SHA256SUMS
  python3 -B portable_lattice/l17/graph-delta/test_graph_delta.py
  python3 -I -B portable_lattice/l17/graph-delta/graph_delta.py < portable_lattice/l17/graph-delta/example.json

Exact dependency provenance_dag.py #146 commit 5f6afb75e3c669dde393c7647fa59e2427aef0a0;
Git blob 6b6100c5eb0b08bcdd89bfd02e95250de1eddbe2, SHA256
ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6. Fixed literal sibling
single bounded read <=65536 bytes + exact hash, compile same verified byte buffer into fresh
private namespace, no import-path search/cache/second file read. Trusted entrypoint,
interpreter, standard library and OS required; not a sandbox. Original embedded only, no
loose overwrite. No native routes, registry/MCP, live source, merge or deployment.
