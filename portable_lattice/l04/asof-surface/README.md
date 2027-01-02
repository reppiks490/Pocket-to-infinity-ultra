# L04-V3-A — exact effective × known as-of surface

Synthetic, offline, bounded revision-identity surface over the caller's two
explicit UTC-second windows. Unlike L04-B, neither effective nor known time
is held fixed. L04-D is single-point retrieval, not the surface.

Input is exactly:
```json
{"revisions":[],"effective_start":"2026-01-01T00:00:00Z","effective_end":"2026-01-01T00:00:05Z","known_start":"2026-01-01T00:00:00Z","known_end":"2026-01-01T00:00:05Z"}
```
Revisions use exact original L04 fields: entity_id, revision_id,
effective_at, recorded_at, flat scalar payload. All supplied rows validate
before any results, even outside windows, including unique global revision IDs
and unique entity/effective/recorded coordinates. No collisions resolved by
arbitrary order, no payload emitted. Both windows half-open [start,end), UTC
seconds only, Gregorian year 0001–9999; equality gives zero area, reversed
window refused. At a point, a row is eligible if its effective and recorded
timestamps are <= corresponding cutoffs. For each entity select greatest
effective, then greatest recorded; late older arrivals cannot displace a
newer effective record but may change an earlier effective slice. Distinct
identities remain distinct even if payloads equal. Simultaneous rows across
distinct coordinates/entities enter atomically, with no intermediate state.
Unselected or future identities are not emitted. Aggregate input, cut and
probe counts reflect the supplied batch and are not an anonymity guarantee.

The independent scan evaluates each Cartesian event-boundary rectangle;
the exact pinned original Python L04 selector is separately recomputed at
all distinct integer corners (start/end-1 on both axes), and any discrepancy
fails closed. Internal event cuts imply no selection change between corners.
A deterministic horizontal-first compression merges adjacent equal states
within each known slab, then extends identical effective-span/state strips
vertically. This is a disjoint, gap-free cover, not a globally minimum
rectangle decomposition. Every nonempty rectangle contains identity
selection ordered by Unicode codepoint entity; no selection is explicit [].
Area = effective duration seconds × known duration seconds; selected area
means at least one identity selected, not total per-entity area. Sum of cell
areas equals window area, empty+selected equals total. Exact Python integers
may exceed safe JavaScript integer range: no JS numeric portability claimed.

Bounded refusal: 1 MiB raw CLI and canonical ASCII API envelope; 256 revisions;
64 axis endpoints incl. window bounds on each axis; 3969 atomic cells;
250,000 atomic-cells × max(1,revisions); 16,384 cumulative atomic identity
entries; 8 MiB canonical output. Original scalar limits also apply. No generic
query executor, network/I/O input paths, install, registry, forecast,
provider data, completeness/authenticity/source truth, extrapolation, real
world trading, or deployment. Lookup only into the generated current report,
outside either half-open domain refused; arbitrary external reports are not
authenticated. Fail-closed fixed CLI error on stderr/exit2, no input echo.

From extracted archive root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l04/asof-surface/test_surface.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l04/test_bitemporal.py
python3 -B portable_lattice/l04/asof-surface/surface.py < portable_lattice/l04/asof-surface/example.json
python3 -B portable_lattice/l04/asof-surface/surface.py --lookup 2026-01-01T00:00:02Z 2026-01-01T00:00:03Z < portable_lattice/l04/asof-surface/example.json
```
API surface(request), lookup(generated_report,effective_at,known_at). Actual
fixture: 20 atomic rectangles → 9 compact cells, 25 exact seconds²; 8 empty,
17 selected. 25 distinct-corner comparisons across atomic cells (counts
include shared points across rectangles). Point (2,3) selects A/new and
B/other; point (1,3) selects A/late-old and B/other. No future end identity.

Dependency integrity is checked before loading: read at most 5148 bytes from
the literal sibling bitemporal.py, refuse symlink/unavailable/size/SHA
mismatch, then compile exactly those verified bytes into a fixed isolated
module name (not sys.path resolution or pyc). Entry points recheck disk
identity; a changed file cannot execute through this loader. An authored,
harmless marker in a disposable synthetic tamper fixture demonstrates the
pre-fix failure and corrected refusal before import; no unknown code is used.
This is dependency integrity, not protection against a compromised Python
runtime or modification of surface.py itself.

Pinned dependency exact #84 parent
d968494fa401e7973d3057314243967b5e60f47a, Git blob
8d529e9e41b9537ab762a3f0dfe96eaef3d7b465, SHA256
aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0.
Original source from verified remote ZIP
c9d4c6db5c7685a247f22ef3bf6b62c103d38b1b4f8eddccb6dcb2ba1217a685.
Observed main 2e89624e4866a340f5280d220dfc602ffef7d58e, coordination #1
comment 8253111541. Dependency and original tests/fixture are reproduced
unchanged for standalone verification only; publish new subtree only.
