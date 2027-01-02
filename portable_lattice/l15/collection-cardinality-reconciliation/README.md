# L15-V4-E — collection cardinality reconciliation

Fixed offline synthetic nested report comparing explicit raw collection
item cardinality with explicit eligible object-item cardinality, under
one literal caller declared collection path. Actual L15-C source-bound
nested criterion and actual original L15 parent-context array contract.
No inferred schema, missing item, identity across snapshots, migration,
source truth/completeness, repair, selection, authorization or action.

Exact request {nested_request,nested_stdout_sha256,collection_path,
raw_cardinality,object_cardinality,array_context_stdout_sha256}.
nested_request is unchanged C with both explicit supplied before/after
resume requests, encoded document field, typed parent path, child
contracts and selected subset/mode. collection_path is the **explicit**
caller-declared prefix; C parent_path must canonically equal that same
path plus exactly one final {"any_index":true} wildcard. No guessing a
collection path or joining other subsets or source events. Empty prefix
means root and is valid. Both cardinality ranges exact {min,max}, integer
0..1000 inclusive, min≤max, not booleans. Raw range applies to length of
actual reached array, object range to count of actual immediate object
items (not qualifying objects or all scalar items). Null and every
nonobject item count in raw length; not eligible object parents. Array
length zero is observed empty, not absent or null.

Actual C exact complete caller stdout SHA256 INCLUDING LF. Independently
reconstruct complete caller supplied source chunks/offsets/bytes/SHA,
LF physical lines including CRLF and final unterminated, reconcile
accepted/rejected exhaustive partition, complete inventory hash, every
accepted document physical and canonical hashes and complete ordered
document list hash. Parse only caller field of accepted scalar envelope; unrelated outer scalar
integers retain original L16 up to512 digits excluding sign, while selected
encoded nested JSON retains original portable exact integer domain.
No rejected line becomes a nested document. Actual original A array-mode
request derived solely from these exact decoded accepted documents:
before/after, parent_path=explicit collection_path, parent_kind=array,
child_contracts=[], parent_cardinality=raw range, co_occurrence=null.
Caller pins exact complete actual A compact sorted ASCII stdout SHA256
including LF. Seven literal exact reviewed source size/SHA checks before
activation; same held buffers staged privately, fixed C and A CLI only,
-I -B, reduced environment, original source unchanged.
No arbitrary source paths/program execution or other dispatch.

Independent iterative expansion of literal key/index/any-index paths
on every accepted document, with explicit missing_key, index_out_of_range,
empty_wildcard, null_intermediate, wrong_kind_intermediate branch failures.
Independently validate actual A terminal kind counts, exact parent and
document denominators, terminal/eligible/null/wrong-kind partition,
path failure counts, expansion count, raw-cardinality counts and source
conservation. Reached arrays only enter raw/object cardinality joint
matrix; terminal null/wrong-kind and failed branches are separate, not
fabricated zero-length arrays. Item type counts conserve raw items:
object,array,null,boolean,integer,real,string distinct. Empty array,
array with no object items and array with any nonobject item separate
overlapping diagnostics. Selected child predicate recalc for every actual
object item, verify C complete eligible-parent and document counts,
selected subset present/nonnull/conform totals with exact fractions,
first-eight witnesses and omitted count. Rejected lines separate.
No parent/data identity inferred or matched across sides.

Per side 3×3 exact count matrix raw vs object cardinality
below_min/within/above_max, exact own marginal counts and both-within
array count/fraction; document counts any terminal, no terminal, any
array, no array, any null/wrong-kind terminal, any raw/object violation,
any both-within array, every reached array both-within, any eligible or
qualifying object item. Every reached-array condition has denominator
documents with ≥1 reached array, never vacuously true when no array;
does not assert failed branches conform. Array condition denominator
actual arrays, null if zero; all counts are descriptive supplied
occurrences, not inferred missing items. No raw values, paths, IDs,
individual hash or witness coordinates in stdout. Request and actual
receipt digests are reproducibility labels, not privacy promises.

Falsifier one document with two arrays length2 and length4; before
object item counts1/2, after2/1, all actual object items qualify.
Identical raw and object cardinality marginals and C parent totals, but
joint both-within count1→0 and joint both-below1→0. Other explicit
tests: missing/null/wrong/empty and typed item kinds, literal "0"
vs array index, nullable and Boolean/int/real, root array and no vacuous
every, rejected/empty and zero denominator, actual1000 item boundary,
five seeded independent recursive tiny controls, stale receipt/path
and seven valid-input marker tamper refusals; actual C/A compatibility
regression for irrelevant outer 9007199254740992 and negative 512-digit
integer, with matching selected nested results; defects fixture includes
wide irrelevant outer scalar. R2 only corrects outer envelope parsing. Eight new distinct methods
and four exact CLI fixtures. Test-first missing entrypoint red then
green, expanded controls; no repeated upstream credit.

Bounds original C per source ≤256KiB/256 physical lines, C request
≤2MiB, derived A ≤1MiB with actual embedded root bounds (20k nodes,
4096 paths, depth24, 1000 array items, ≤2048 terminal occurrences and
8192 traversal states per side), outer raw/canonical ≤2MiB+4096,
producer stdout≤4MiB, output≤256KiB, fixed180s each and original nested
deadlines. Strict outer UTF8 duplicate/decimal/exponent/-0 metadata
refusals; encoded inner portable numbers (int ±2^53−1, finite lexical
real ≤512), original typed source domain. Invalid request/pin/
invariant failure static stderr exit2, no partial output. Trusted
interpreter/OS/stdlib, not hostile-host sandbox. No live/private data,
credentials, network, install, provider, native/registry, merge,
deployment, adoption or held paths.

Exact #147 1e6fc6fc689d5a554ea0fb1fa9a48d67aedfad89; #83 reviewed
immutable 5dcdb556af17d64d2c27f2475dfe4f87fc5c7422. SOURCE_PINS lists
exact original bytes and Git blobs; all dependencies archive-only.
Lead retains admission/review.

From extracted root:
    P=portable_lattice/l15/collection-cardinality-reconciliation
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_cardinality.py" -v
    for n in joint-shift defects rejected-empty root-array; do
      python -I -B "$P/collection_cardinality.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
