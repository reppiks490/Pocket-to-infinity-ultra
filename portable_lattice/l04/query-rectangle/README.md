# L04-V3-C — exact query-rectangle acceptance

Fixed synthetic offline consumer of the existing L04-V3-A effective × known
selected-identity surface. Unlike A (one complete surface) and V3-B
(two-snapshot identity delta), this answers whether one nominated entity
selects one of the caller's explicit allowed revision identities throughout
an uncertain two-clock rectangle, and where it does or does not.

Request is exactly:
- surface: complete original A input, revisions plus effective_start,
  effective_end, known_start, known_end; half-open UTC-second axes.
- surface_sha256: SHA256 of actual A report canonical compact sorted ASCII JSON
  (no newline); recompute and compare, never trust external cell tables.
- entity_id: original nonblank Unicode string ≤256 codepoints.
- allowed_revision_ids: zero through 256 unique nonblank strings under same
  original identity shape. Empty allowed set is valid. Unknown/future IDs may
  be nominated but never imply selection; only actual selected target IDs
  appear in result. No auto-resolving duplicate identities or coordinates.

Result partitions the complete caller-defined rectangle, each cell having
allowed_selected, disallowed_selected, or no_selection status. The last is
not an invented revision. Actual A independently validates all supplied rows
even if outside windows; A's compact cell boundaries refined and actual A
lookup performed at distinct integer corners (start/end-1) for every cell.
Target-only selected ID must agree at all corners. Independent totals directly
from original A cells must match refined status and identity areas.

Acceptance is all if every positive-area cell selects an allowed identity,
none if no allowed selection anywhere, partial otherwise. Zero-width or
zero-height rectangle returns unavailable_zero_area, not vacuous all; reversed
refused. Exact integer area is effective duration seconds × known duration
seconds, not probability, time likelihood, confidence, forecast, inferred
policy/authorization, source completeness or chronology truth.

Two separate connectivity partitions: same status and same exact selected
identity (including null no-selection). Rectangles connect only through full
refined-grid adjacent edges, not diagonal corner contact. Each component is a
disjoint union of referenced rectangular cells, not necessarily a rectangle;
holes are not filled and no bounding boxes substitute for true covered area.
Every component contains exact sum area and its lexicographically earliest
integer corner (known then effective) as minimum witness, and every nonempty
status has one earliest witness across components. This is a witness per
component, not globally minimum rectangle decomposition or minimum geographic
distance. IDs same across cells do not prove payload equality. No raw payload,
other entity identity, or unselected/future identity list emitted: nomination
entity only, allowed-set digest and count. Digests do not authenticate or
protect private data; hashes and structural diagnostics can still reveal
information. Synthetic inputs only.

Limits: original A 1 MiB canonical nested request, 256 rows, 64 boundaries
per axis, 3969 atomic rectangles, 250k atomic work, 16384 state entries,
8 MiB A output and original scalar bounds. New 2 MiB outer raw/canonical
JSON, 256 allowable IDs, 64 refined boundaries per axis, 2048 refined cells,
2,000,000 bound on 4 * refined cells * max(1,A cell count), 8 MiB canonical
output. Exact Python integers can exceed portable JS number; no JS parity.
Fixed CLI with no arguments, duplicate JSON keys, malformed UTF8 or
invalid values refused with sanitized stderr/exit2 and no partial stdout.

From extracted archive root:
```sh
python -B -m portable_lattice.l04.query-rectangle.query_rectangle < portable_lattice/l04/query-rectangle/example.json
python -B -m unittest -v portable_lattice.l04.query-rectangle.test_query
```
Actual fixture 2×2: four different selected identities, two allowed diagonals,
two disallowed diagonals; 2 allowed and 2 disallowed seconds², four separate
status components, four identity components, no-selection 0, partial. Equal
area with adjacent allowed cells instead has a single allowed component.
Separate falsifier only one disallowed point in a 2×2 rectangle prevents all
even when other three points are allowed. No source truth, extrapolation,
arbitrary query/dispatch, real provider data, trading, registry, install,
runtime integration or deployment.

Exact A and root dependency literal fixed paths/size/SHA preflight before A
compilation; actual A bytes compiled in fixed isolated module, A's reviewed
root gate rechecks then compiles exact original selector. API rechecks both
disk pins. Missing or changed source refuses; no arbitrary import resolution.
Not a sandbox for hostile Python runtime or concurrent filesystem changes.

New 8 test methods: 100 independently dense integer grids and BFS status/ID
component oracles, 100 permutation repeats; actual pinned A and fixed C CLI,
malformed/duplicate/invalid future/tampered digest/UTF8/caps/pin refusals;
early/late Gregorian exact area >2^53; actual 45×45 refined cells 2025 pass,
46×46 2116 refuse before lookup; allowable IDs 256 accept and 257 refuse;
separate no-selection and zero area. No claim prior tests/new source adopted
on main or deployed.
