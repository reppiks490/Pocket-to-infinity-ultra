# L17-V3-B — declared producer descendant transitions

Fixed offline comparison of two explicit caller-supplied declared DAGs; distinct
from L17-V3-A reverse target ancestry and the earlier single-graph impact tool.
The actual exact reviewed A audit runs on both graphs, with its reverse targets
empty, and verifies both graphs, graph counts, edge conservation, original
canonical graph claim digests and structural deltas. B then performs separate
forward searches from the explicit nominated producer step IDs. A nomination
is just caller intent, not a claim that the step or its content changed.

Input: JSON object with exactly before, after, changed_producer_ids. Each graph
is the original L17 dataset and step schema: datasets with dataset_id, kind
(external/generated), sha256; steps with step_id, inputs and outputs. Producer
IDs are unique nonempty original step IDs present in at least one graph, even if
they have no output edge. Empty input graphs and empty nominations are valid.
A step and a dataset with the same literal ID are distinct typed nodes.
Original A validation refuses invalid graph structure, unresolved references,
cycle, ambiguous producers, wrong dataset kind/producer, invalid shapes,
duplicate IDs or references. No results from partially invalid graphs.

Each producer's before/after status is present or absent, separate from an
isolated present producer. Every descendant except the producer itself appears
once in that producer's union of before/after reachable nodes, with typed ID,
before/after witness (null on unreachable side), explicit transition
(newly_reachable, removed_reachability, retained_witness_changed or
retained_witness_unchanged), and separate declared digest-change indicator only
for dataset nodes declared in both graphs (otherwise null). A removed
reachability result is NOT a claim that the target was removed from the graph;
the graph delta reports actual declared node/edge identity additions/removals.
For each reachable node a deterministic lexicographically smallest shortest
forward path is reported; sorted neighbors and FIFO traversal establish this
tie break. Path roles are input/output; no claim all shortest witnesses are
represented. Counts conserve both reachable sets and their union. A node may
be reached by several nominated producers, intentionally counted separately
under each. No aggregate unique impacted population is asserted.

Exact example: root initially produces p and q, middle consumes p/q to produce
out. Afterward alternate produces p, root still produces q; out retains its
digest and distance of three edges from root, but the shortest witness changes
from root→p→middle→out to root→q→middle→out. p is no longer reachable from root;
alternate was absent before. Separate fixture control changes only a digest
while retaining the witness. No physical data is read or mutated. The digest
is a declared label; equality does not prove equal content. Path changes do
not prove source truth, completeness, causal dependency, deletion,
invalidation, scheduling or any action. No execution or dispatch of graph
steps, registry/native routes, provider access, deployment or live data.

Bounds: strict UTF-8 JSON, duplicate keys and numeric tokens refused, raw
512 KiB, A limits each graph to 256 datasets and steps and 1024 edges,
16 nominations, at most 50,000 cumulative returned path-node occurrences
across both sides/all nominations, max canonical output 4 MiB excluding
trailing newline. No silent truncation; refusals return exit 2 and no stdout.
Original A distinguishes structurally invalid graphs (INVALID_GRAPH) from
shape/cap errors (INVALID_INPUT). Input order is intentionally irrelevant.

Dependency gate: exact immutable #146 parent
a8f4f1b593b98e04dd526763c55a346313674f79, A graph_delta.py
blob d54172d7d44492f153a0f597fb670270d5eb2f68, 7046 bytes SHA256
37f20be9220487cfa24211cffe968e4cd05a82abd2b0cee66cb93e190fcd0d3d;
original provenance_dag.py blob 6b6100c5eb0b08bcdd89bfd02e95250de1eddbe2,
8332 bytes SHA256 ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6.
Literal paths; both length+SHA pins checked before exact A buffer compilation;
A's own fixed loader rechecks the original and compiles its verified bytes.
No input-selected imports or cache activation of either dependency. Trusted
entrypoint, interpreter, stdlib and OS required; not a sandbox. Dependency
files embedded inside package only, unchanged; no loose publication overwrite.

Verification: nine methods, 120 independent graph pairs × three nominated
producers checked by independent level-path enumeration with lexicographic
tie oracle, exact typed witness roles/distances/transition conservation. Explicit
diamond, digest-only edit, absent/isolated, reorder, unknown/duplicate IDs,
numeric/malformed/invalid graph, 256-step and 16-nomination actual caps,
512 KiB accepted/+1 refused, cumulative witness cap refused, benign dependency
marker tamper refused before activation. Representative diamond test red before
implementation; red transcript sanitized path strings only. Controls are not
additional test methods. Actual source ZIP and fixture check:

    sha256sum -c SHA256SUMS
    python3 -I -B portable_lattice/l17/descendant-delta/descendant_delta.py < portable_lattice/l17/descendant-delta/example.json | cmp - portable_lattice/l17/descendant-delta/example.expected.json
    (cd portable_lattice/l17/descendant-delta && python3 -B -m unittest -v test_delta.py)

No full-repo suite, integration or runtime claim. Claim #1 comment 8254231127,
observed main 115820c3ea48b78a7b70525648569b9a54980bb0.
