# L03-V3-B — sharp conditional distinct grid occupancy bounds

An explicit *conditional* combinatorial model, not actual timestamps or inferred occupancy.
Each supplied observation must choose exactly one feasible expected UTC grid **point** inside its
declared half-open range, and multiple observations may share a grid point. This is the same
point (not overlapping time bin) semantics as validated L03-V3-A. No actual observation
presence, timestamp, minimum physical occupancy, likelihood, source truth or off-grid
behavior established. The hypothetical endpoint assignments name grid indices only, not
reconstructed actual observation timestamps.

Exact input contract is L03-V3-A: start, end (canonical UTC seconds), integer step_seconds,
observations array with unique nonblank ID, earliest, end_exclusive. Positive-width
half-open observation ranges; ranges may partially/wholly lie outside the declared grid.
Grid points start + j*step < end, step 1..31,622,400, 64 observations and 64 grid points,
256 KiB raw JSON. Duplicate keys/IDs, invalid timestamps, reversed or zero-width ranges,
noninteger steps and bounds violations refuse with exit 2 and no stdout.

Actual exact L03-V3-A audit supplies all feasible sets, maximum one-to-one matching and
minimum vertex cover. Any empty feasible set means the all-observation conditional model
is INFEASIBLE: report empty-set IDs, null bounds, null certificates, full upstream partial
matching receipt separately. Do not silently drop an observation or extrapolate. Empty
observation collection (even empty grid) is feasible with exact occupancy [0,0].

Minimum: each nonempty feasible set is a contiguous interval of grid indices. Sort
intervals by increasing right endpoint; when none of the previously selected points lies
inside the interval, choose its rightmost grid point. Record the interval that forced
that choice. Those chosen intervals are pairwise disjoint, making any feasible full
assignment require at least their number of distinct points. The chosen stabbing points
cover every interval. Assign each observation a selected point it allows; this executes
the matching lower bound. The lower certificate contains selected point indices,
pairwise disjoint forcing observation IDs and the full hypothetical assignment; code
verifies pairwise disjointness, coverage and exact count.

Maximum: exact L03-A matching cardinality K bounds distinct occupancy above (each occupied
point can select one distinct observation that chose it). Its same-size minimum vertex
cover verifies the upper bound. Assign matched observations their matched point; each
unmatched observation has a neighbor that is already matched, otherwise the matching
could be augmented. Choose such a neighbor for each unmatched observation. Verify every
ID is covered once and every chosen point is feasible, with exactly K distinct points.
Result reports only sharp lower and upper endpoints, no likelihood or additional claim
about intermediate occupancies. Upstream forced/optional classification remains only
among maximum matchings, not forced among every possible full assignment.

Exact fixture three ranges [0,3), [1,4), [2,5) over five grid points, min1 (shared point2)
and max3; full distinct occupancy bounds [1,3], exact minimum/maximum witnesses.
Hall competition, fully off-grid/outside, disjoint/touching, strictly excluded end,
degenerate exact occupancy, multiple optima and zero observations exercised separately.

17 actual test methods and one exact CLI fixture; independent full assignment enumeration
for 36 exhaustive two-range cases and 120 seeded range sets <=6 observations/points.
Each compares exact feasibility, minimum/maximum occupancy, full assignment validity,
distinct counts, stabbing and disjoint forcing set witness. 64 bound and malformed refusal
tests, preflight changed dependency and disposable benign timestamp-valid bytecode cache
ignored. Four representative red tests before CLI existed, additional test-layout error
fixed in disposable cache fixture (retained transcript), final suite green; no full-project
TDD claim. Controls not extra methods.

From a fresh source capsule extraction:
  sha256sum -c portable_lattice/l03/occupancy-bounds/SHA256SUMS
  python3 -B portable_lattice/l03/occupancy-bounds/test_occupancy.py
  python3 -I -B portable_lattice/l03/occupancy-bounds/occupancy_bounds.py < portable_lattice/l03/occupancy-bounds/example.json

Exact original L03-A source archive from #109 commit 0bcec6ee7feffa31f869d670d604b10f206753f4,
Git blob 854e33eb7f3f9cc6c94010d34f74844eb780600a SHA256
ee6dc20d80b7c0df3af9e2051ebe7a962b8e7a3a3a0bf4c81b7c47531b6ac134.
Preflight exact two fixed source buffers with bounded read, byte length and SHA check
before activation, compile same bytes. The original L03-A module's fixed root import is
bound to verified in-memory grid_coverage (no bytecode cache) and its original SHA check
must also pass; restore import path after loading. Trusted entrypoint/interpreter/stdlib/
OS required, not sandbox. No arbitrary caller-chosen code or source path. Embedded original
dependency copies only; no loose original overwrite, native exposure, registry or deployment.
