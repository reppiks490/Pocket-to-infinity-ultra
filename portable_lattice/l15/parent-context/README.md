# L15 V3-A: typed nested parent-context contract

Fixed offline audit of **explicit** parent-occurrence shape contracts against
two supplied synthetic document collections. Wildcard child marginal counts
do not reveal whether fields co-occur within the same parent. This producer
counts actual eligible parent instances and keeps document denominators
separate. No scalar values in output, inferred schema, array identity,
source completeness, truth, migration authorization or native activation.

From verified standalone source ZIP root:

```sh
python -B -m portable_lattice.l15.parent-context.parent_context < portable_lattice/l15/parent-context/example.json
python -B -m unittest -v portable_lattice.l15.parent-context.test_context
```

Request has exactly `before` and `after` document arrays,
`parent_path`, `parent_kind`, `child_contracts`,
`parent_cardinality`, and `co_occurrence`.
Typed parent path is a list with <=24 segments, each exactly one of
`{"key":"literal"}`, `{"index":0}` (0..999 exact array index), or
`{"any_index":true}` (all actual array items). Empty path selects
document roots. Literal keys including "0", empty strings, dots and
Unicode are never interpreted as array indexes or dotted expressions.
A branch may stop because the key/index is missing, wildcard array empty,
intermediate null, or wrong intermediate kind. These are branch-attempt
counts, not counts of documents; one document can contain multiple
terminal occurrences and multiple failed branches.

Parent kind is exactly "object" or "array". Every terminal is
eligible of requested kind, null, or wrong kind; only eligible
occurrences enter contract denominator. Whole-document denominator
counts documents with any terminal, any eligible parent, or any
eligible parent violation. Null/missing/wrong-kind parents do not turn
into missing child rows or get treated as contract-valid.

Object mode: 1..16 unique immediate literal child keys, each contract
exactly `key`, `allowed_kind` (boolean/integer/real/string/array/object),
`required` bool, `nullable` bool, `cardinality` null or
`{"min":N,"max":N}` (0<=min<=max<=1000) only if allowed_kind is
array. Parent_cardinality null. Per child: absent/null/nonnull counts
partition eligible occurrences; required missing, forbidden null,
wrong kind, array cardinality low/high are mutually exclusive violations.
Cardinality checked only for correct-kind nonnull array and explicit
cardinality. Optional absence and permitted null conform. Null is never
silently treated as a missing child. JSON int vs finite real distinct
under original L15 lexical semantics; boolean distinct from integer.

Optional co_occurrence is null or exactly two distinct declared child
keys in caller-specified left/right order. Both present, left only,
right only, neither partition eligible objects, presence includes null.
Both nonnull separately counted. Both conforming means both contracts
satisfied, including optional absence or permitted null; not necessarily
both present. Array mode: empty child contracts, null co_occurrence,
explicit parent_cardinality; count below/above/within for every eligible
array, including empty array. No array-element contract inferred.

Report exact parent and document denominators, distinct rate fractions
(null when denominator zero), independent parent-violation and document
parent-presence rate direction (null when either denominator zero).
Witnesses are one-based document ordinal, concrete typed prefix or
parent path, code, optional literal child key and zero-based unreached
path step. At most 32 witnesses per side in deterministic document/
path/contract traversal order, exact total/shown/omitted counts. No
scalar data values returned; labels/path keys and digests can themselves
be sensitive. This is not privacy or authenticity proof.

The exact original L15 compare validates **all supplied documents**,
including unselected branches. Exact positional path type counts are
independently projected through the declared typed pattern to cross-check
terminal occurrence types. The root structural receipt canonical SHA and
new request canonical SHA bind supplied content. Root dependency literal
sibling nested_shape.py, exact 7604 bytes and hard-coded SHA-256, checked
before activation. Same SHA-verified bytes compiled under one fixed
private identity, no second source read, cached bytecode, import-path
resolution or caller-selected code. Missing or altered dependency exits
2 before a benign marker activation; exact pin runs.

Caps: old L15 combined input shape limits (1000 docs per side, 20k
nodes, 4096 paths, 24 depth, 128-byte keys, 4096-byte text, 1000 array
items), 1 MiB raw and canonical request, 512-character finite real token,
2048 terminal occurrences and 8192 traversal states **per side**, 16
child contracts, 32 witnesses/side, 4 MiB output. Strict JSON UTF-8,
duplicates and invalid/nonfinite numeric input refused. Malformed/input
limit failure yields exit 2 sanitized stderr JSON, no partial result.
Violations in a valid supplied dataset return exit 0 diagnostic report.

Test-first exact fixture, equal wildcard marginals/different parent
co-occurrence, literal "0" versus array zero, dotted/astral keys,
missing/null/empty parents, required/null/type/cardinality conditions,
120 seeded independent recursive parent enumeration and child-condition
oracle cases, exact positive terminal/expansion/contract/wire caps and
overflow refusals, output cap, full validation outside selected path,
actual legacy root CLI structural receipt comparison, and disposable
same-length/oversize/missing/exact dependency controls. No browser/device,
registry, live sources or deployment.
