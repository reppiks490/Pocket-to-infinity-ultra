# L03-V3-H — anonymous exact occupied-point multiplicity

Fixed offline synthetic analysis of multiple hypothetical labeled
observations sharing caller-declared UTC grid points, not actual timestamps,
duplicates, physical co-location, load, duration, allocation, probability,
confidence or source completeness. Prior D exact cardinality spectrum,
E run topology, F regional occupancy and G paired support count occupied
sets/tuples but do not distinguish multiplicity shape within one occupied
set. This adds anonymous concentration diagnostics, not a recommendation
or selected assignment.

Exact request {spectrum_request,spectrum_stdout_sha256,cardinality}.
spectrum_request is original D with grid_request and explicit required/
prohibited point indices; caller SHA is actual D sorted compact ASCII
JSON stdout including LF. Actual D and B fixed CLI recomputed; exact
nested receipt linkage and A independently reconstructed UTC point and
feasible edges checked. Same original literal conditions, caller
integer k in 0..min(observation count, grid points); no selected lower k.

Independent exact count-vector DP: coordinate i tracks number of labeled
hypothetical observations assigned to grid point i; each observation
contributes exactly one feasible coordinate increment. Duplicate count
vectors preserve multiplicity as exact integer weights. Validate each
intermediate sum against product of feasible choices, total weights,
all D unrestricted/constrained/excluded cardinality histogram rows,
actual B min/max, original D maximum counts and distinct maximum occupied
mask count. Internally derive occupied-set mask only for literal conditions
and validation. No count vector tied to positions, raw ID, mask or
assignment emitted.

At nominated k under same required/prohibited conditions, group profiles
by sorted descending positive multiplicities. Each profile sums to number
of supplied observations and contains k positive entries. Return profile
weight (number of full labeled hypothetical assignments), peak
multiplicity, number of multiply occupied points, and exact number of
unordered distinct labeled observation pairs sharing a hypothetical
point (sum of choose(m_i,2)). Profiles intentionally discard position
information, and no actual duplicate observation inferred. Exact
conservation of selected cardinality count. Feasible but zero constrained
support retains empty profiles; no unconstrained support separately
classified. If any supplied observation lacks feasible point, model
unavailable and profiles/count null, not a claim of zero co-location.
Empty grid/roster yields one empty assignment at k0 with peak0, pair0.

Falsifier: four named observations forced to two points: three on first
and one on second vs two on each. Both have same occupied set, same
cardinality2 and topology, each one hypothetical assignment. Profiles
[3,1] and [2,2], peak3 vs2 and co-located pairs3 vs2. Both exact CLI
fixtures. This is materially distinct from occupied mask overlap or
region counts, and may expose conditional concentration without
selecting or recovering actual timestamps.

Inherited ≤6 observations, ≤12 grid points, ≤8 original literals.
At stage j, max count-vector states choose(n+j-1,j), ≤choose(17,6)=12376;
labeled weight ≤12^6, no full assignment enumeration in implementation.
Actual complete 6×12 boundary verified, DP peak12376, cardinality2 count
choose(12,2)*(2^6−2)=4092. Outer raw/canonical≤256KiB+1024; original
D request ≤256KiB, output ≤1MiB. Actual fixed prior D/B CLI stdout checked
≤4MiB+1 (original cap); deadline30s each. Strict UTF8 JSON duplicate-key,
invalid number grammar, bad shape/digest/literals/cardinality or
dependency mismatch rejects exit2 sanitized error/no stdout. No provider,
external data, network/install, arbitrary dispatch, registry/native,
merge/deploy. Trusted runtime/stdlib/OS required.

Five literal reviewed source sizes/SHA preflight before activation,
same checked bytes privately staged, only fixed actual D/B -I -B commands,
reduced environment and nested reviewed closure checks. Exact source
dependencies embedded in ZIP only; no loose original replacement.

From extracted root:
    P=portable_lattice/l03/occupancy-multiplicity
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_multiplicity.py"
    python -I -B "$P/multiplicity.py" < "$P/example-concentrated.json" | cmp - "$P/example-concentrated.expected.json"
    python -I -B "$P/multiplicity.py" < "$P/example-balanced.json" | cmp - "$P/example-balanced.expected.json"

Eight methods including 20 independent seeded direct Cartesian labeled
tuple oracles, actual 6×12 bound, two forced profile falsifiers,
undefined/empty/zero, nontrivial multiple profiles with literals, exact
wire boundaries and five changed/missing dependency refusals. Two exact
CLI fixtures, no repeated upstream method credit. Claim #1 8269384716,
#109 exact parent a4e1a01504b23fc9978b751dce9dfaa6ea5f4a1a, main
93772d21ba373c248f5eb0d4a9db30ab3b859d75. Source only.
