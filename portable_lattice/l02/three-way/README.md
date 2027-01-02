# L02-V3-A — conservative three-way reconciliation preview

Unlike L02-B linear replay and L02-I multi-snapshot chain, this preview reconciles two branches against an explicitly supplied common base. Exact #85 parent 07f80c7f7430d77b837144105ead6662a63f3c52, main 308fc681f69ad26e5038592bbbd27c9d75911340; claim #1 8252777991. No source truth, ancestry inference, real-world entity identity, authorization, mutation, provider, registry, arbitrary dispatch or deployment claim.

## Input and output

Strict UTF-8 JSON envelope exactly `base`, `left`, `right` (arrays of flat scalar JSON records), `key_fields` (ordered 1..8 distinct nonnull literal key names), and optional `expected_receipt` (exact formerly generated report). API `preview(base,left,right,key_fields,expected_receipt=...)`; pass parsed typed Python JSON values. JSON decimal/exponent tokens parse into finite binary64 values; distinct lexical forms with the same binary64 value are not distinguishable. Boolean, integer, real, string, signed real zero, absent field and explicit null remain distinct per original L02 canonical serialization. Exact original physical row order is not preserved, only multiplicity and typed values. Duplicate key groups are never individually paired.

For each typed key, B/L/R are the exact row multisets (including identical occurrence counts):

| Condition | Status | Chosen group |
|---|---|---|
| B=L=R | unchanged | B |
| L=R and L differs from B | same_change | L once |
| R=B and L differs | left_only | L |
| L=B and R differs | right_only | R |
| Both differ from B and from each other | conflict | withheld |

Even disjoint field changes on the same key conflict unless the complete resulting multisets are equal. No auto-conflict resolution or inferred identity. Deletion vs modification conflicts; identical deletions combine once. Every input record is validated before any branch result. A conflict yields exit 0 diagnostic with `merge_available=false`, `merged_rows=null`, `merged_verification=null`; no partial merged rows emitted. Otherwise `merged_rows` is a deterministic canonical-token-sorted full list with multiplicity and exact supported values, and verification proves each of base/left/right to merged through pinned L02 comparison + exact inverse replay. Base→left and base→right proof summaries always provided; all verified endpoints compared to supplied actual multisets, not just receipt claims.

Per-key diagnostics include type-sensitive key SHA, each side's count and exact canonical multiset SHA, duplicate-group marker, and selected group count/hash (null if conflicting). Group count categories are disjoint and sum to the union of typed key groups. Group list order follows pinned L02 canonical key token order. Input key labels and conflict row values are not emitted, but digests are **not** privacy preserving or signatures; merged rows contain full original supplied values if available. Use synthetic or specifically authorized data, never publish private records or even sensitive hashes. No external authenticity, common ancestor proof, privacy or provenance claim. Optional receipt exact canonical comparison recomputes everything from supplied inputs; altered counts, report structure, boolean/numeric type or row values refused. Omitted receipt and explicit null differ (null invalid).

Bounds: 4 MiB raw strict JSON, 1000 rows per supplied snapshot and result, 128 combined fields and 128 UTF-8 bytes per field name, text up to 4096 UTF-8 bytes, integer magnitude ≤2^53−1, finite binary64. All three supplied snapshots' combined canonical row bytes ≤1 MiB; each inherited L02 comparison/replay pair has its own 1 MiB combined canonical row budget and 4 MiB delta report budget, so a large otherwise feasible candidate may refuse at verification rather than weaken safety. Preview output ≤4 MiB plus LF. No partial stdout on malformed/oversized/unsupported/tampered input; static JSON stderr and exit 2. No file writes or external side effects by preview.

## Reproduce from source ZIP root

```sh
sha256sum -c portable_lattice/l02/three-way/SHA256SUMS
PYTHONPATH=. python -B -m unittest discover -s portable_lattice/l02/three-way -v
PYTHONPATH=. python -B portable_lattice/l02/three-way/three_way.py < portable_lattice/l02/three-way/example.json | cmp - portable_lattice/l02/three-way/example.expected.json
PYTHONPATH=. python -B portable_lattice/l02/three-way/three_way.py < portable_lattice/l02/three-way/example.conflict.json | cmp - portable_lattice/l02/three-way/example.conflict.expected.json
PYTHONPATH=. python -B portable_lattice/l02/three-way/parity.py | cmp - portable_lattice/l02/three-way/parity.expected.json
```

Python standard library, verified 3.12.16. ZIP includes exact unchanged root multiset_delta.py and replay/replay_delta.py for self-contained replay; integrated source uses those exact siblings, do not overwrite them. No browser/native route or deployment proof. The independent typed Counter oracle uses packed IEEE-754 binary64 bits for floats and separate type tags; checks actual group counts, canonical digest witnesses and merged multiset, not a second call to the implementation. 12 new unittest methods (216 exhaustive one-key multiplicity-state triples, 96 generated branch swap/permutation cases with independent oracle, fixed cases, API and actual CLI bounds/refusals). Separate 70 actual CLI valid diagnostic cases: 49 complete merge previews, 21 withheld conflicts, 1374 checked key groups, 13 actual CLI refusals, 3 additional positive calls (receipt production, verification, exact raw cap). For 22 of the valid cases, 92 direct pinned producer CLI + 92 direct pinned replay CLI calls confirm branch and resolved merge proof hashes plus inverse data; these are executions, not newly added methods. Two exact CLI example outputs. No routine native wrapper replay, no claim of installed host capability.
