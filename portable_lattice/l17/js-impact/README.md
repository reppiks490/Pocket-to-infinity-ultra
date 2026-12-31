# L17-C · independent JavaScript declared-lineage reachability

Pure ES module, standard async Web Crypto SHA-256, separate fixed Node stdin CLI. Independently implements the read-only declared metadata mathematical projection of reviewed L17-B. This reports reachability in **supplied metadata only**, not actual invalidation, dataset content changes, step execution, scheduling, action plans, dependency installation, provider/network access, source authenticity or completeness. It never opens a declared identifier as a path or performs a declared step. No browser or cross-OS compatibility claim.

## Run

Verified on preinstalled Node v24.24.0 and Python 3.12.16, Linux. From a clean SHA-verified source ZIP extraction:

```sh
sha256sum -c portable_lattice/l17/js-impact/SHA256SUMS
node --test portable_lattice/l17/js-impact/test_impact.mjs
node portable_lattice/l17/js-impact/cli.mjs < portable_lattice/l17/js-impact/example.json | cmp - portable_lattice/l17/js-impact/example.expected.json
python3 -I -B portable_lattice/l17/js-impact/parity_witness.py | cmp - portable_lattice/l17/js-impact/parity.expected.json
python3 -I -B portable_lattice/l17/js-impact/verify_receipt.py | cmp - portable_lattice/l17/js-impact/evidence.expected.json
```

The reusable ES module has no Node-specific imports; exports async `impact({datasets,steps,changes})`, `decode(Uint8Array)`, `canonical(value, ascii=false)`, and InvalidGraph. It expects plain JSON data and a host implementing standard TextEncoder/TextDecoder and Web Crypto SHA-256. Browser behavior has not been exercised. Node CLI accepts no operation name or arguments, only one bounded JSON request on stdin. Success: exact deterministic compact ASCII JSON + LF. Refusal: exit 2, no stdout, generic INVALID_INPUT or INVALID_GRAPH error on stderr.

## Exact supplied graph contract and bounds

- `datasets`: unique literal `dataset_id`, lower-case 64-hex `sha256`, exact `kind` external/generated. `steps`: unique literal `step_id`, explicit `inputs` and `outputs` lists of known dataset IDs, no duplicate reference within one role. Dataset and step can share the same literal ID; typed nodes remain distinct, including NUL or astral codepoints inside IDs.
- A generated dataset must have exactly one declared producer; external must have none. Known references, producer inventory and acyclicity checked before reachability. Kahn elimination is only an integrity check; no step order or action plan emitted.
- `changes`: nonempty explicit distinct dataset seeds, each with `dataset_id,before_sha256,after_sha256`; before digest must exactly equal the declaration, after must differ. No file is read, hashed or changed. Digests are supplied claims, not verified content.
- Bounds as reviewed L17-B CLI: 512 nodes per type; 256 references per input/output role; 4096 total declared edges; 32 changes; nonblank IDs up to 256 Unicode codepoints, rejecting unpaired surrogates and Python-equivalent whitespace-only text; strict 2 MiB raw UTF-8 JSON, 50,000 total witness nodes per result and 8 MiB compact ASCII output. Strict parser rejects duplicate decoded keys, all numeric tokens, invalid UTF-8/BOM, extra/missing fields, invalid shape and malformed JSON. Parser depth/token caps exceed this supported schema. API accepts ordinary plain data, not arbitrary executable runtime objects. No raw source payload schema.

## Mathematical output

Claims hash exact SHA-256 over ASCII domain `pocket-lattice-l17-claims-v1` + NUL + sorted compact non-ASCII-escaped UTF-8 JSON of declared dataset/step metadata and sorted references. Codepoint sorting matches reviewed Python rather than JS UTF-16 default. Directed adjacency is typed dataset→step for input, step→dataset for output. For each explicit seed, deterministic BFS with sorted neighbors yields shortest alternating typed path witnesses. Seeds are distinct from affected **nonseed** dataset IDs; a seed can also be reached from another seed. Combined ancestor sets record all explicitly changed ancestor datasets whose directed paths reach each affected dataset. Weak connected-component reachability distinguishes disconnected datasets from weakly related but not forward-reached nonseeds. Result preserves exact graph counts, flags, typed paths, role sequence and witness node totals; no source contents, producer execution or mutation.

## Actual verification

Nine Node test methods. Independent actual Node CLI comparison against two pinned exact reviewed Python source files: 128 deterministic generated valid DAG requests, all distinct; 11 fixed positives (isolated, shared seed/multi-ancestor, same literal ID across types, astral/BMP sorting tie, NUL, zero-input/output steps, exact node/reference/seed/identifier/input boundaries, near witness-node budget); 32 negative cases covering producer/ref/cycle/duplicate-ID/change failures, strict digest boundaries, malformed transport, witness-node and output-byte overflow. All 139 positive full reports match original Python byte-for-byte. All 32 actual negative Node and Python CLI invocations match refusal error bytes, exit 2 and empty stdout. Independent oracle uses topological edge relaxation for minimum distances and union-find for weak components, verifies directed edges/alternation, exact graph claims and counts, seed/multi-ancestor/affected/weak/disconnected sets, 779 shortest paths and 51,705 total witness nodes across all fixed/generated cases (aggregate, not one output or extra tests). The original L17-B synthetic fixture also matches Node stdout byte-for-byte. Receipt records 171 actual Node CLI parity invocations, not unittest methods. Repeated clean replays are not additional unique cases.

Claim #1 comment 8245394307; base a95d82db1019157b0c17f49c13caba6b03be8b21; reviewed PR #146 head 378fc74e173993bc54c6d17351f5d4e5d4f8d065, exact L17-B source ZIP SHA-256 ca1cb31aebce0d9f640db42515d86f45067857990f5a98e60a24225b0b7c8218. Both exact Python sources independently matched immutable GitHub Git blob identities. Standalone ZIP includes them only for the parity witness; the independent JS CLI does not import Python. Original source unchanged. IDs and digest claims can themselves be sensitive; use synthetic or authorized metadata and do not publish confidential values.
