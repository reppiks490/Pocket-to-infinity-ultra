# Pocket Lattice L17-B — declared lineage reachability

Original offline Python 3.10+ standard-library metadata impact audit.
Uses exact reviewed L17 provenance_dag.audit as a mandatory gate. This
is declared dependency reachability, not a provenance-qualified claim
or actual dataset revalidation/invalidation. Does not execute a step,
read dataset paths, infer effects, create an execution plan or dispatch,
or make source completeness claims.

From source ZIP root:

```sh
python3 -B -m portable_lattice.l17.impact.lineage_impact < portable_lattice/l17/impact/example.json
python3 -B -m unittest discover -s portable_lattice/l17/impact -v
```

One strict UTF-8 JSON envelope <=2 MiB exactly contains datasets, steps,
changes. Dataset and step declarations follow L17 exact schema, capped
at 512 nodes per type and 4,096 declared edges (<=256 refs per role).
Changes is 1–32 unique records
`{"dataset_id":"id","before_sha256":"...","after_sha256":"..."}`.
Each ID exists literally in declared inventory; before digest exactly
equals inventory SHA, after digest must be distinct valid lowercase
64-hex. IDs are nonblank bounded strings and type namespaces distinct.
No input-supplied paths are opened or interpreted. Duplicate JSON keys,
malformed records, numeric values, caps or digest mismatches refuse
with fixed INVALID_INPUT JSON stderr exit 2, no stdout. If L17 finds
semantic graph integrity failures (cycles, missing refs, multiple
producers, external output, or undeclared generated producer), fixed
INVALID_GRAPH stderr exit 2 with no reachability result. API:
impact(datasets,steps,changes).

Only valid graph traversed. Directed edges dataset→step (input),
step→dataset (output). Per seed reports every reachable *downstream*
dataset excluding seed itself, deterministic shortest alternating
typed-node witness, edge roles and distance. Sorted neighbor BFS
chooses lexicographically first shortest route (type/id order).
No execution or topological step order is returned. Combined affected
IDs union per-seed downstream sets, including a changed seed only if
reachable from another seed; nonseed affected IDs separately listed.
Each affected dataset lists all changed upstream ancestors and flag
when multiple. Unreached nonseed IDs separate from seeds; weakly
disconnected means no undirected path to any changed seed; weakly
related but not reached means a connection exists only without
following directed downstream reachability. Declared inputs/digests
are asserted metadata, not verified dataset bytes.

Witness count cap 50,000 typed nodes and serialized output cap 8 MiB + LF.
Reject oversized result without partial output (no truncation that could
hide reachable datasets). Six tests include 150 independent seeded DAG
oracle cases checking reachability and shortest path distance, typed
witnesses/actual edges, deterministic ties, semantic graph invalidity,
20 invalid/bound refusal requests, weak-related-vs-disconnected IDs and
exact CLI sample. Source archive includes pinned exact original L17
module from verified original ZIP; integrated source uses sibling.
No provider, registry, network, external dependencies or writes.
