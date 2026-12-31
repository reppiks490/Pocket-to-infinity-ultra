# L15-C — wildcard array-item structure drift

Compare bounded JSON document versions at exact literal object keys and
fixed wildcard array item segments, collapsing positions of array items
without inferring which item is which. Distinguish **node occurrences**
from **document presence**: ten array items at a wildcard path in one
document are ten occurrences but one document containing that path.
Record per-type, explicit null, empty-object and empty-array occurrences
plus per-document absence/presence and any-null/any-nonnull counts.
All committed example inputs are synthetic.

This is a distinct companion to original L15 positional path audit
and L15-B flat-record parity witness. It invokes the exact reviewed
L15 comparator first, to validate both snapshots. An independent traversal
then counts wildcard occurrences and document sets. Independently collapse
**every original positional path** into its wildcard counterpart and
compare per-path occurrence/type/empty-container counts, plus total node
conservation on both snapshots. The original positional output is not
included or hashed in the wildcard result so array permutation does
not alter the result merely through positional evidence.

## Run

From the self-contained source ZIP extraction root, Python 3.10+
standard library (verified here on 3.12.16):

```sh
sha256sum -c portable_lattice/l15/wildcard/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l15.wildcard.test_wildcard_shape
python3 -B -m portable_lattice.l15.wildcard.wildcard_shape < portable_lattice/l15/wildcard/example.json
python3 -B -m portable_lattice.l15.wildcard.wildcard_shape < portable_lattice/l15/wildcard/example.json | cmp - portable_lattice/l15/wildcard/example.expected.json
```

API `compare(before,after,mode)`, mandatory mode:
- value: each supplied arbitrary JSON value is one document, even empty
  array/object or null.
- documents: each supplied value is an array of arbitrary JSON documents
  (collection wrapper is not a document node). Empty dataset means zero
  documents. CLI UTF-8 JSON exactly containing before, after, mode.
  Success emits deterministic compact sorted ASCII JSON plus LF, exit 0;
  invalid input, bounds or source/invariant mismatch exit 2, static
  stderr and no partial stdout.

## Path and counting contract

Root path `[]` appears even when both document collections empty (zero
occurrences). Object member segment `{"key":"literal"}`; array item
segment `{"any_index":true}` independent of actual index. These tagged
objects distinguish keys such as "any_index", "*", "", "0", dotted or
slash-containing strings from wildcard segment. Literal Unicode keys
not normalized. No user-provided wildcard expression, matching predicate
or dispatch; every array index collapses to the same fixed tag at its
nesting level. Array reordering at any depth preserves aggregate result;
duplicate item multiplicities are not dropped. Changes in order or
item identity are intentionally invisible. Paths sort by typed tag then
literal key; ancestors before descendants.

Each path's before/after:
- occurrences = count of matching actual nodes, can exceed document count.
  types map counts object, array, null, bool (boolean), integer, real,
  string. Empty object/array counts are subcounts, not extra nodes.
  Array container itself is counted at its path; items at appended
  wildcard segment. No scalar values emitted.
- documents_present = documents containing one or more matching nodes;
  documents_absent = all supplied documents minus documents_present.
  documents_with_null = documents with at least one null at path;
  documents_with_nonnull = documents with at least one non-null node.
  They may overlap in one document. These are not null-node occurrence
  fractions and do not imply mandatory schema presence.
- presence_change, types_added/removed (includes null) and
  absent_rate_change, null_document_rate_change, nonnull_document_rate_change
  compare exact observed categories or exact integer cross-products with
  **all-document denominator** per side. No rate based on node
  multiplicity or imputed missing array elements. If either document
  collection empty, comparison unavailable, directional type changes
  withheld and rate/presence label uncomparable_empty_dataset.
- nodes_before/nodes_after sum occurrence counts of all wildcard paths and
  equal actual pinned L15 node totals. positional_aggregate_verified=true
  records successful cross-check of wildcard occurrence/type/empty-container
  counts against original positional path collapse, not equality of
  positional reports. Document presence independently counted via a set
  per document, because summing positional presence would double-count
  documents containing multiple matching indices.

## Bounds, scope and provenance

CLI envelope at most 1MiB, strict duplicate decoded JSON keys and invalid
Unicode/nonfinite numbers refused. Original L15's **full positional
validation bounds still apply** even if a wildcard result is small:
combined 20k document nodes, 4096 positional paths, depth up to 24
segments, 1000 documents per side in documents mode, 1000 array elements,
128 object fields, 128 UTF-8 bytes per key, 4096 per string, portable
integer ±(2^53−1), finite reals, combined key/string and positional path
UTF-8 payload bounds. Wildcard paths additionally capped at 4096 unique
typed paths and 1MiB compact serialized wildcard path bytes, output
≤4MiB. No normalization, missing-item inference, array identity/row
matching, wildcard requiredness inference, declaration validity, data
imputation or source completeness. observation_only=true,
array_identity_inferred=false and source_completeness_verified=false.

Base `b5a2ec877391b710e84a3487b6f91e3673b2d107`, issue #1 claim
8244823736. Exact #147 parent `467df46168762d2f7ef99bdb37aae0bcafea928a`;
original L15 nested_shape.py SHA-256
`04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d`
(7,604 bytes) extracted independently from exact L20 source ZIP
`795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f`.
Original code and L15-B evidence unchanged. Exact reviewed dependency
size/SHA verified before calls and included unchanged in package. Trusted
runtime/import environment required; file pins are integrity checks, not
a sandbox. Tests include 36 independent recursive synthetic case pairs
(one test method), nested reorder/multiplicity, document/null overlap,
root/container counts, maximum original node bound, malformed/refusal,
actual CLI and injected positional aggregate mismatch. Key names and
aggregates may be sensitive even without scalar values; publish only
sanitized synthetic evidence. Original project-specific new code,
no copied external implementation or dependency, network, external
action, registry change or deployment. Owner licensing decisions apply.
Repo-native use requires exact original dependency; next review by
shared integration lead after independent readback/replay.
