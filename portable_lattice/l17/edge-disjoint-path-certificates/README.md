# L17-V3-E: mathematical directed edge-disjoint path certificates

Fixed offline synthetic mathematical comparison of two explicit typed
acyclic declared lineage graphs. Input exact all_path_request (L17-D
with actual C/B/A receipts) and expected full canonical D JSON SHA-256
(no terminal LF). Recompute actual pinned D and bind complete receipt.
No graph alteration, edge removal action, ranking, source reliability,
operational resilience, causal inference, proof of content correctness,
actual execution, dispatch or deployment. Pure declared graph arithmetic.

For each supplied pair and version, unit capacity on every original
declared directed edge (step/dataset types distinct; not physical
bandwidth or execution). Deterministic lexical residual BFS builds an
integer unit flow; each augmentation increases value one, reverse residual
steps cancel flow mathematically, not changes to original graph.
When target no longer reachable in residual graph, residual-reachable
source-side S and complement T form an exact partition of the entire
original supplied graph. Crossing original directed edges S->T yield
upper bound: every declared source-target path crosses at least once.
Unit flow decomposed deterministically into k distinct-edge paths, proving
lower bound k. Verify exact path edges belong to original graph and
actual D all-path candidate set, pair endpoints correct, paths acyclic
and no edge reused across family, every path crosses partition once,
flow conservation at every original typed node, all selected flow
decomposed, exact crossing count=k. Matching lower/upper cardinality
certificates prove edge-disjoint path quantity without enumerating all
paths in production. No claim of unique path family or unique partition.
If both endpoints present but unreachable, exact zero family/cut
certificate; if an endpoint absent, distinguish absent status and null
certificate. Actual D total count and status parity, singleton
mandatory edge iff reachable edge-disjoint count1 (mathematical only).

Report exact before/after cardinalities and one deterministic certificate
per version plus whether those certificates equal, not a ranking.
Falsifier equal three all-directed paths and no mandatory edge, but
first graph has two independent source outputs (one fans out to two
alternatives) -> maximum edge-disjoint2; second has three separate outputs
leading to same target step ->3. Separate residual reassignment
counterexample requires a reverse residual step to achieve2. No real
edge removal or operational change; partition and paths only mathematical
witnesses; IDs synthetic and may be sensitive.

Bound D 64 typed nodes,128 edges,8 pairs, each flow <=128 augmentations,
bounded BFS residual arcs and <=128 total edge uses across family.
Wire/canonical wrapper524288B, output1MiB incl LF. Fixed source
lengths/SHA of five literal dependency files preflight all before
same-buffer D activation, nested D/C/B/A exact identity gates preserved.
Trusted interpreter/entrypoint/controlled extraction, no hostile runtime
sandbox, no user-selected dispatch. Strict UTF8 JSON duplicate keys and
numeric tokens refused, exit2 no partial stdout. Source-only not registry,
native, production or actual lineage truth.

Eight actual test methods: 18 seeded graph-pair independent tiny complete
DFS path-set packing and exhaustive node-side partition minimum oracle;
equal path count different disjoint, residual reversal, absent and
unreachable, typed collision, deterministic permutation and stale receipt,
64-node/124-edge direct control, benign source tamper. One fixed actual
CLI fixture. No repeat upstream method credit.

From verified extraction:
```sh
cd portable_lattice/l17/edge-disjoint-path-certificates
python3 -B test_certificates.py
python3 -I -B edge_disjoint.py < example.json | cmp - example.expected.json
```
