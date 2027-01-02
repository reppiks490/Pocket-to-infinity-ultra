# L17-V3-G · Content-bound relationship checks on declared dataset paths

L17 A–F analyze declared graph changes, path multiplicity, mandatory and
optional waypoints, and mathematical edge-disjoint certificates. A valid
graph alone does not show that a caller's intended parent-child row
relationships are well-formed or content-bound. This fixed L07→L17
handoff links an actual valid declared DAG to explicit caller-named
foreign-key checks on exact supplied row arrays, then counts syntactic
source-dataset→target-dataset paths by whether every traversed
input→step→output transition has a passing explicit check. No actual
lineage, relationship inference, source authenticity, graph changes,
scheduling, step execution, dispatch or recommendation.

A path is only a syntactic traversal of the supplied DAG. For a step
that has several inputs and outputs, the declared graph permits a
syntactic input→step→output traversal for each declared input/output
pair. That is NOT evidence of a real dependency or transformation
between each pair. A relation check is explicitly supplied for one exact
pair; unreviewed paths remain unreviewed. Passing an explicit FK check
does not prove a step runs, produces those rows, or derives its output
from its input. No payload joins, row pairing beyond actual L07 key
classification, or automatic repair.

Run from clean source ZIP extraction root, Python standard library:

    P=portable_lattice/l17/relationship-path-integrity
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/relationship_path_integrity.py" < "$P/example.json"
    python3 -I -B "$P/relationship_path_integrity.py" < "$P/example.passing.json"
    python3 -I -B "$P/relationship_path_integrity.py" < "$P/example.unreviewed.json"
    python3 -I -B "$P/relationship_path_integrity.py" < "$P/example.empty-child.json"
    python3 -I -B "$P/relationship_path_integrity.py" < "$P/example.unreachable.json"
    python3 -B "$P/test_integrity.py"

Input exact {graph,graph_receipt_sha256,row_digest_domain,dataset_rows,
relationships,source_dataset_id,target_dataset_id}. graph is actual
original L17 DAG request {datasets,steps}; complete actual graph
receipt must hash to explicit supplied graph_receipt_sha256. Both endpoints
are explicit distinct declared dataset IDs, not steps. Graph must be
valid (otherwise withhold), no inferred graph repair. Row digest domain
exact literal "utf8_sorted_json_rows_v1": SHA256 of canonical UTF-8
compact sorted-key JSON encoding of the supplied **row array**,
ensure_ascii=False, no terminal LF, finite portable scalars, no Unicode
normalization; original row order and duplicate rows preserved. It
must equal the graph dataset declaration's SHA256 for each supplied
row array. This is a specific caller-declared digest convention, not
assumption that all real L17 dataset hashes use it. No external files
opened, no source provider or authenticity assertion.

dataset_rows array 0–16 distinct objects {dataset_id,rows}, exactly
the IDs used by the supplied relationship objects, ≤128 total rows;
other graph dataset claims remain unbound/unreviewed. relationships
0–8 distinct objects {parent_dataset_id,step_id,child_dataset_id,
parent_keys,child_keys,receipt_sha256}. Parent must be declared input
of that exact step, child its declared output, both row arrays provided.
Ordered composite keys explicit in original L07 contract. receipt_sha256
binds complete actual L07 report for those exact parent and child rows
and keys. Actual graph and FK report digests use canonical ASCII-escaped
compact sorted-key JSON UTF8 excluding LF, distinct from row-array
digest domain. Exact row digest mismatch refuses even if a relation
receipt is reproducible. Null/absence, duplicates, bool/integer/real/
text and signed real zero remain distinct; L07 validates all supplied
scalar payload fields, not only declared keys.

Two literal exact reviewed source buffers (L17 root and L07 root)
verified length/SHA before same-byte activation; no arbitrary caller
paths, cached module lookup or dispatch. Integrity pinning is not a
hostile runtime sandbox. Actual L17.audit checks declared DAG validity
and receipt. Independently reconstruct typed graph adjacency and
Kahn order, verify exact edge count and actual topological-order
validity, enumerate only finite syntactic input/output transition
triples. Each caller relation invokes actual L07.audit; compare full
receipt digest and independently recompute direct canonical typed-key
parent and child outcome counts with null/absence/duplicate/orphan/
ambiguous distinction. Strict passed check requires every parent row
unique and each child valid, child array nonempty. Any bad parent/child
outcome is checked failure (even with zero child rows). Clean zero-child
is explicitly unqualified/unreviewed, not vacuous pass. Every unchecked
syntactic transition is explicitly unreviewed and listed as such.

Independent bipartite path-count DP computes full exact source-to-target
count. Separate compressed dataset transition DP uses exact step identity
and OR of two flags: checked failure, unreviewed (unchecked/clean empty
child); verify four disjoint category counts sum to original full
declared count. No path expansion in production and no path list. Report
graph/input/receipt/dataset digests, explicit endpoints and transition
IDs, aggregate L07 outcome counts/receipt hashes only for caller checks,
exact status and detail reason for all transitions, total declared path
count and four exact decimal string counts all_checked_pass,
failure_only, unreviewed_only, failure_and_unreviewed. No row/key
payloads, raw offender row indexes or actual inferred record identities.
Reachable and unreachable distinct; checked pass only within this
explicit supplied evidence contract, not certification of any real
pipeline, probability, full graph truth or actual relationship.
Dataset/step IDs, digests and counts can expose information:
synthetic/public-safe inputs only.

Caps: ≤32 declared datasets and 32 steps (64 typed nodes), ≤128 actual
declared edges and ≤128 syntactic input/output transition triples,
≤16 supplied dataset arrays (128 total rows), ≤8 relation checks,
524288 combined wire bytes and 262144 output bytes; original root
scalar, key, field and ID bounds inherited. Strict duplicate key,
invalid receipt/row hash/unknown relation/invalid graph/cap/source drift
refuses exit2 sanitized stderr/no partial output. Valid unreachable or
unreviewed path result exit0. No inferred failure of a real pipeline.

Synthetic counterexample valid diamond R→p→B→r→T and R→q→C→r→T,
same exact topology and two declared paths across scenarios. First
explicit R/B and B/T relation pass, R/C orphan fails, C/T unchecked;
one all-checked pass path and one both failed/unreviewed path. Second
caller supplies corrected content-bound C example and explicit passing
C/T relation, both mathematical paths all checked pass; no actual
repair performed. Other fixtures unchecked-only, zero-child unqualified,
and unreachable. Test-only independent direct typed tuple/float.hex FK
and tiny exhaustive path oracle, 20 seeded graph cases, exact 4096
path count boundary example, typed distinction and duplicates, bad
parent/empty child, content hash stale despite consistent relation
counts, order change, malformed link/graph/wire/source. No registry,
native/host, merge, deployment or operational claims. Original exact
runtime dependencies embedded ZIP only, no loose source edits.

Claim #1 8269751455, #146 parent61801c58b47322db5bc2f2e286fde7847a9e3ad9,
observed main3773e1c2ff2301219792fc6ee3db1a92078167be, L07 exact
4a2aac0ad218f49db96cb1ca5ed93835c0856e96.
