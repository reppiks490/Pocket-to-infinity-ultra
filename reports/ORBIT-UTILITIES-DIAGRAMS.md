# Offline text, exact-math and diagram tools

## What main added and Pocket now exposes

Latest main added seven small standard-library utility workers and six
abstract graph workers. Pocket now registers them as first-class local routes
with typed output contracts, 13 witnessed input examples, planner replay, and
two multi-step recipes. The Atlas has one-tap text inspection and diagram audit
flows. These are fixed computations; there are no provider calls, installs,
network access, expression execution or filesystem writes.

### Text and exact math

- `text.reading_estimate` counts Unicode words under a documented token rule
  and computes an exact rational duration at a selected 60–600 WPM. It is an
  estimate, not a comprehension or reading-speed measurement.
- `text.ari_readability` returns the exact ARI fraction and a rounded score.
  Sentence chunks are punctuation-based; abbreviation handling, language
  calibration and grade placement are not inferred.
- `text.unicode_inventory` reports literal codepoints, Unicode names,
  categories and counts for up to 4,096 characters. It applies no normalization
  and does no identity inference.
- `text.literal_case_format` formats up to 64 explicit ASCII word tokens into
  six naming styles; it does not parse source code or infer tokens.
- `math.integer_base_convert` converts canonical signed integer strings
  exactly between bases 2–36, up to 128 digits.
- `math.integer_to_english` formats US cardinal words for signed integers under
  one trillion.
- `math.combinatorics_counts` returns exact combinations, permutations and
  factorials as decimal strings for `n ≤ 500`.

### Abstract diagrams

All six diagram tools accept simple undirected graphs with at most 128 unique
ASCII labels and 512 distinct edges. They reject loops, duplicate/reversed
duplicate edges, unknown node references, asymmetric or nonbinary matrices,
and malformed shapes.

- `diagram.degree_summary`, `diagram.components` and
  `diagram.forest_summary` report degrees, isolates, connected partitions,
  cycle-space ranks and tree/forest properties.
- `diagram.adjacency_matrix` preserves supplied node order and returns a
  symmetric binary matrix. `diagram.from_adjacency` checks symmetry and the
  zero diagonal before rebuilding the graph.
- `diagram.compare_structure` reports literal added and removed nodes/edges,
  independent of input order and edge direction. It makes no claims about
  identity, causality or equivalence in a real system.

The `text_inspection` recipe composes reading estimate, readability, Unicode
inventory and literal case formatting over the caller's supplied text and
tokens. The `diagram_audit` recipe creates an adjacency matrix, reconstructs
the graph, checks exact structural equality, and calculates degrees,
components and cycle properties. Both recipes return every step result and
preserve bounded local-only execution.

## Run

```sh
python3 -IBS pocket.py pilot counts
python3 -IBS pocket.py pilot describe math.combinatorics_counts
python3 -IBS pocket.py pilot plan - < examples/orbit-text-inspection.json
python3 -IBS pocket.py pilot plan - < examples/orbit-diagram-audit.json
```

Review each plan digest before running it with
`python3 -IBS pocket.py pilot run - --approve REVIEWED_SHA256 < workflow.json`.
The worker code needs only CPython's standard library. The optional editable
XLSX transport verifiers use `openpyxl==3.1.5` (MIT), already listed in
[`portable_transforms/requirements-qa.txt`](../portable_transforms/requirements-qa.txt).
That is QA-only; it is not required by Pocket's runtime. No package was
installed for this work.

## Reconciliation and verification

The unified source pack contains 226 executable worker operations. The Orbit
catalog exposes 264 IDs including one study; the optional W08 package adds
1,089 distinct local IDs and shares four names, for 1,353 combined IDs.
`pilot counts` now reports ten actual recipes. The 13 workers are real
entrypoints, not aliases or references; their parent implementations live in
`portable_utilities/` and `portable_diagram/`.

- Direct utility suite: seven routes, 28 positive calls, 34 refusals.
- Utility suite through unified MCP: the same 28 positives and 34 refusals.
- Utility workbook transport: eight calls, one XLSX readback.
- Direct diagram suite: six routes, 20 positives, 29 refusals.
- Diagram suite through unified MCP: the same 20 positives and 29 refusals.
- Diagram workbook transport: eight calls, one XLSX readback.
- Planner replay: all 150 witnessed native examples execute and replay with
  zero external calls.
- The Atlas mobile-viewport receipt covers both new quickstarts plus CSV and
  PNG flows; it checks results through Pocket, invalid data refusal, zero
  remote requests and zero page errors.
- The full unified receipt validates all 226 workers and boundary controls;
  the full MCP inventory replay records the new workflows and route joins.

Machine-readable receipts are in `reports/receipts/utility-*.json`,
`diagram-*.json`, `orbit-image-native.json`, `orbit-image-inventory.json`,
`orbit-image-w08.json`, `atlas-image.json` and `unified-226.json`.
Algorithm provenance and source checksums remain alongside each worker pack.
The separately hosted public metadata MCP adds four optional network reads;
they are not counted as local utility operations or included in these worker
checks. Its bounds and provider receipts are documented in
[`ORBIT-PUBLIC-METADATA.md`](ORBIT-PUBLIC-METADATA.md).
