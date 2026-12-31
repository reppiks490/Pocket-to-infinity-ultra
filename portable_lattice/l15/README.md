# Lattice L15 — nested JSON shape version audit

Compare bounded versions of a JSON structure at exact typed paths, preserving
literal object keys and zero-based array indices without ambiguous dotted or
slash notation. Record the root and empty containers. Count observed path
types, missing paths and explicit nulls per document without exporting scalar
values. Useful for comparing nested import artifacts or schema migration
samples before choosing mapping changes. All committed sample inputs are
synthetic.

Requires Python 3.10+ (verified here on 3.12.16), no dependencies,
installations, network, account access, connector, or writes to caller files.

```sh
python3 -I -B nested_shape.py < example.json
python3 -B -m unittest -v test_nested_shape
sha256sum -c SHA256SUMS
```

Direct API: `compare(before, after, mode)`. CLI reads one strict UTF-8 JSON
object exactly containing before, after, mode. The mode is mandatory to
distinguish a root array from a document collection:

- `value`: each supplied value is one JSON document (including null,
  empty object, empty array and scalar); denominators both 1.
- `documents`: each supplied value is an array of individual arbitrary
  JSON documents. The collection wrapper itself is not a document node.
  Paths refer to positions inside each document, not document order.

Result is deterministic JSON, exit 0; invalid input exits 2 with static
stderr and no partial stdout.

## Exact path and count contract

- Root path is `[]` and always appears, even if both document collections
  are empty (zero observed roots). Object key segment is `{"key":"literal"}`;
  array index segment is `{"index":0}`. The key "0" has a different
  identity from index 0; dotted, slashed, empty or Unicode keys are literal.
  No normalization, joining, escaping conventions beyond JSON, wildcard
  array paths, array element identity matching, or index-insensitive
  comparison. Array insertions may shift paths; do not infer element edits
  without independent identity evidence.
- `paths`: sorted exact typed paths; ancestors precede descendants;
  index segments before key segments, numeric ordering within indices and
  literal code-point ordering within keys. Document order in documents
  mode has no bearing on results.
- For each path, `before` and `after`: present count (number of documents
  containing path), absent count (denominator documents minus present), and
  type counts: object, array, null, boolean, integer, real, string. All
  counted types sum to present. Empty_objects and empty_arrays are
  separately reported subcounts of object and array, never added again
  to total nodes. A scalar parent or nonmatching ancestor makes a descendant
  absent, not null. Equal-looking boolean, integer, real and string remain
  distinct. JSON lexical float/exponent parsed to real; integer tokens to
  integer. Numeric values are not used in shape comparison.
- `nodes_before`, `nodes_after` count all observed document nodes, including
  containers and root, equal the sum of present counts across paths.
  Presence_change labels introduced, removed, observed_on_both_sides,
  or uncomparable_empty_dataset. Types_added/removed are observed type
  differences, including null. If either document collection is empty,
  comparison_available is false and directional type/rate changes are
  withheld rather than claiming absence of a contract.
- Absent/null rate changes compare exact cross-products of counts and
  document denominators, not rounded percentages. Null count means
  observed path explicitly null and uses all documents as denominator.
- `observation_only: true`; no declared-schema validation, type coercion,
  rename inference, value comparison, causal inference, contract
  compatibility certification or API/provider coverage claim.

## Limits and privacy

CLI input cap 1 MiB UTF-8. Combined 20,000 document nodes (all roots and
containers count), 4,096 distinct paths (including root), depth up to 24
segments, up to 1,000 documents per side in documents mode, 1,000 items
per array and 128 keys per object. Object keys ≤128 UTF-8 bytes, text
values ≤4,096 UTF-8 bytes; combined key/string payload bytes ≤1MiB and
combined compact serialized typed-path UTF-8 bytes ≤1MiB (prevents deep
prefix amplification). Direct API enforces the same structural and
payload/path bounds; raw transport cap applies only to CLI. Integers
±(2^53−1), finite real values, unique JSON object keys, valid Unicode
scalar strings only. Malformed and oversized input, unsupported types,
cyclic direct API input (exceeds depth), invalid modes and extra envelope
fields refuse. Report contains key names, indices and counts, not scalar
values; key names/aggregates may still be sensitive. Use authorized inputs
and sanitize before sharing.

Original project-specific standard-library implementation; no copied
third-party code, dependency or independent license grant. Owner's project
release/licensing decisions apply. Base
`69ca61a43e267439fd10e0c803a3908a2ca6eb5f`, claim #1 comment 8243738935.
Distinct from L01 flat-record schema reporting, config.json_profile's
single-value profile and Saffron S09 fixtures: nested per-path document
version comparison with typed segment identities. No shared registry,
live site or deployment change. Next: integration lead independently
review exact source and replay tests before selecting a route.
