# L04 V3-B — exact bitemporal selected-identity surface delta

Fixed offline comparison of two **actual recomputed** L04-V3-A selected
revision identity surfaces over the same caller-supplied effective x known
UTC-second half-open windows. Synthetic supplied data only; no chronology
truth, payload equality, source authenticity/completeness, extrapolation,
registry, native runtime, live data or deployment.

From the verified standalone archive root:

```sh
python -B -m portable_lattice.l04.asof-surface-delta.surface_delta < portable_lattice/l04/asof-surface-delta/example.json
python -B -m unittest -v portable_lattice.l04.asof-surface-delta.test_delta
```

Exact request keys `before`, `after`, `before_surface_sha256`,
`after_surface_sha256`. Each before/after is a complete original A request:
revisions, effective_start, effective_end, known_start, known_end. All
four window boundaries must match literally. A validates **all** supplied
revision rows independently, including outside window; duplicate revision
IDs, coordinate collisions, invalid timestamps/payloads refuse. Expected
surface digests are lowercase SHA-256 of the actual A report canonical
ASCII JSON, sorted keys, ensure_ascii=true, compact separators, no LF.
Both A surfaces are recomputed and full receipt digests matched before
refinement; no external supplied cell table is accepted. Source payload
values are never emitted; request digest binds the supplied content but
is not authentication or privacy. Original A's actual selected identity
rules are preserved.

Union of both exact compressed A cell boundaries subdivides the common
domain into deterministic known-then-effective refined disjoint cells.
For each cell query **actual original A lookup** on both recomputed
reports at all distinct integer corners (start/end-1 on each axis).
All corners must agree within each side. This does not interpolate beyond
either A cover. Positive-area half-open windows in integral UTC seconds,
zero-width/height has no cells, reversed refused.

Entity universe is ONLY entities selected somewhere in at least one
positive-area surface; no identities selected nowhere or exclusively
future emitted. Per entity classification: gained (before absent, after
selected), lost (before selected, after absent), changed (both selected
different literal revision IDs), unchanged selected (same selected ID),
unchanged absent (neither). Entity-qualified identity: the same literal
revision ID moving between entities is loss/gain. Different IDs with
equal payload are changed; same ID with different payload is unchanged
**identity**, not verified payload equality. No assumption revisions are
immutable or chronology genuine.

Exact area is effective width seconds times known width seconds. Every
entity's five categories sum to the entire window area. Aggregate entity
area is *window area times selected entity count*, NOT unique geometric
area. The before/after selected identity areas are independently checked
against original A cells. Each refined witness lists only entities
selected on either side, with nullable before/after revision IDs and
classification. Unchanged-absent area included in per-entity totals,
not enumerated as identity rows for every empty cell. Empty refined
cells have transitions []; all cells conserve geometric area. Exact
Python integers may exceed JS portable numeric range; no cross-language
numeric portability claim.

Bounds: original A 1 MiB canonical request each, 256 revisions each,
64 endpoints each axis, 3969 rectangles, 250k atomic work, 16384 state
entries and 8 MiB output, original scalar limits. New 3 MiB outer raw
and canonical JSON, 96 shared axis boundaries per axis, 2048 refined
cells, 2 million bound on 4 * cells * max(1,sum A cell counts) lookup
work, 16384 listed transition entries, 8 MiB canonical output. All
inputs/limits/digest mismatch fail closed with exit2 sanitized stderr
JSON, no partial stdout. No generic query or arbitrary dispatch.

Exact original A and original bitemporal selector source are literal
fixed files, preflighted for exact size SHA-256 and symlink refusal
before any activation. Compile the same verified A bytes, not a second
read/import-path lookup/cache; A's own exact literal selector gate then
rechecks and compiles the reviewed selector bytes. Missing or altered
either dependency refuses before activation. Not a sandbox for hostile
Python runtime or arbitrary concurrent filesystem modifications.

Test-first synthetic tests include 80 independent tiny dense grid
enumerations at every integer point; late older revision, equal
payload/different ID, same ID/different payload, ID moved entity,
future-only ID exclusion, zero domain, extreme Gregorian area, order
invariance, actual original A CLI lookup on 6 explicit points, changed
digest/identities/windows and invalid future row refusals, real shared
boundary overflow and output/work/transition caps, actual 3 MiB wire
acceptance and dependency preactivation controls. Exact fixture replay.
