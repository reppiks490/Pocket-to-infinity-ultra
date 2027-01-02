# Pocket Lattice L17 · Declared dataset lineage DAG integrity audit

Offline, deterministic audit of explicit synthetic dataset declarations and step input/output references. It never reads file paths, fetches artifacts, executes steps or validates source content. SHA-256 values are unverified claims supplied by the caller; the report binds those claims to a digest but cannot attest to the datasets themselves.

## Run

Python 3.9+ standard library.

```sh
python3 provenance_dag.py < example.json
python3 -m unittest -v
sha256sum -c SHA256SUMS
```

API `provenance_dag.audit(datasets,steps)`. Strict JSON envelope exactly those two arrays. Dataset records exactly `{"dataset_id":"raw","sha256":"…64 lowercase hex characters…","kind":"external"}`; kind external or generated. Step records exactly `{"step_id":"transform","inputs":["raw"],"outputs":["clean"]}`. IDs are literal, nonblank Unicode, max 256 code points with no unpaired surrogates; IDs unique within type, step/dataset namespaces separate. Each role's reference set cannot repeat an ID; same ID in both roles is permitted as an auditable self-use claim. Max 10,000 datasets and 10,000 steps, 256 refs per role, 50,000 total references and 4 MiB UTF-8 CLI input. Any invalid schema or numeric field, repeated JSON key, noncanonical digest, duplicate ID/ref, excessive size is a refusal (CLI exit 2, sanitized JSON stderr, no partial stdout; API ValueError). Structurally valid yet inconsistent graph reports return exit 0 with valid=false.

Graph uses typed dataset and step nodes, edges dataset→consuming step and producing step→dataset. A generated dataset must have exactly one known producer; an external dataset must have none. Every input/output reference must target a declared dataset. Invalid references reported by exact step/dataset IDs and role; zero/multiple producer and external producer conflicts reported independently, with no selection. All known declaration edges still included for structural cycle diagnostics under ambiguity; missing references not materialized as nodes or edges. Step with no inputs is allowed, as is output-less consumer; disconnected components allowed.

Iterative strongly connected component detection reports each cyclic component with all typed nodes and one deterministic closed path witness. A step consuming its own output is a two-edge cycle through its dataset. Witness is lexically anchored followed by shortest deterministic breadth-first return path; it proves a cycle in supplied known claims, does not enumerate every cycle. Counts include exact known/declared/missing edges, conflict category counts, cyclic component counts and total edges in returned witnesses. No Cartesian expansion on multiple producers.

Only if all graph diagnostics are clean does deterministic Kahn ordering return the full typed topological node order and projected step order. Conflicts, missing references, cycles or undeclared generated producers suppress both orders entirely (null). Lexically smallest available typed node selected. Not an execution plan or proof that a real pipeline can run.

Canonical dataset claims and step claims are returned, sorted by ID and input/output references; `claims_sha256` hashes UTF-8 compact sorted-key literal-Unicode JSON object with keys datasets,steps preceded by ASCII domain `pocket-lattice-l17-claims-v1` and a zero byte. Reordering declarations or role arrays leaves receipt unchanged; changing a claimed dataset digest changes it. No provider truth asserted.

Synthetic example: raw external → A → clean generated → B → summary generated, four edges and no integrity violations.

Source base `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`, coordination claim 8243738935.
