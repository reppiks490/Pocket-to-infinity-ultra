# L03-V3-A – uncertain UTC grid coverage frontier

Fixed offline combinatorial tool for declared timing ranges. Distinct from L03 exact observations,
multi-source coverage, variable grids and native continuity. Existing exact L03 defines a
bucket as an expected UTC grid **point**, not any sample within its enclosing interval. This
extension preserves that meaning: grid points start + i*step while point < end; an edge exists iff
earliest <= grid point < end_exclusive. Overlap with a bucket's enclosing time interval is
not enough. A one-second range [observed_second, observed_second+1s) reproduces exact aligned
occupancy; an off-grid second creates no edge. Ranges must have positive width, may extend
outside the window, and may have no feasible point.

Input envelope: start, end, step_seconds, observations. Each observation: unique nonblank
UTF-8 id <=128 bytes, earliest, end_exclusive. Canonical Gregorian UTC second strings only,
strict integer step 1..31,622,400 seconds, start <= end, 64 grid points and 64 ranges maximum,
256 KiB raw input. Duplicate JSON keys, floating numeric fields, invalid calendar dates, malformed
or reversed ranges, duplicate identities and over-limit inputs refuse with exit 2 and no stdout.
Leap seconds unsupported, as in the original tool. No data is fetched or imputed.

Maximum cardinality bipartite matching uses distinct observation IDs and distinct expected
grid points. Unmatched ranges are allowed: matching is a witness to possible **distinct**
coverage, not a claim all declared ranges can be realized by distinct observations. Multiple
observations could in reality share a grid point, or be off-grid. The witness lists bucket
indices only, not a reconstructed timestamp assignment. It never establishes actual occurrence,
source truth, minimum physical occupancy, independence, or an estimate of observation time.

The deterministic matching is proven maximal by a same-size minimum vertex-cover witness:
verify each matched edge exists, endpoints unique, every graph edge covered, and equal sizes.
The alternating-reachability Hall set U and exact neighbor set N(U) satisfy
|U|-|N(U)| = observation_count - matching_size, including isolated observations; deficiency
zero may yield an empty set. For every bucket, recompute maximum coverage when that bucket is
deleted. It is forced iff removal reduces optimum. A nonisolated bucket that is not forced is
optional: if unmatched in a maximum witness, switch the matched neighbor to this bucket
(an unmatched neighbor would contradict maximality). An isolated bucket is uncoverable.
"Forced" means forced **among maximum-cardinality matchings**, not necessarily observed truth.

Exact synthetic fixture includes Hall competition for one point and flexibility over three more:
three ranges [00,01), one range [01,04), an outside range. Maximum 2 distinct buckets,
one forced, three optional, one uncoverable in 5-point domain; Hall deficiency 3.
16 test methods, 36 exhaustive two-range cases across all positive ranges on three points,
120 seeded exhaustive-assignment comparisons (<=6 observations and <=6 grid points), separate
positive/boundary/refusal and exact legacy CLI comparison. Every oracle case enumerates *all*
partial injective assignments, independently checks maximum and bucket membership across all
optima, candidate edges, matching legality and both dual witnesses. Counts are controls, not
additional methods. Initial red transcript used four representative tests before CLI existed;
additional exact-CLI degeneracy count field test red then green. No claim of full-project TDD.

Run after extracting the source capsule:
  sha256sum -c portable_lattice/l03/uncertain-grid/SHA256SUMS
  python3 -B portable_lattice/l03/uncertain-grid/test_uncertain_grid.py
  python3 -I -B portable_lattice/l03/uncertain-grid/uncertain_grid.py < portable_lattice/l03/uncertain-grid/example.json

Dependency: reviewed original L03 grid_coverage.py exact Git blob
4c1f1d1ab22752cfadf81a7676f7c11cc3334362 from #109 historical commit
f9301b9c0713730788afb0edd314b9cf1297221f. Embedded source is exact, never rewritten.
Its SHA-256 is checked before import. Only own uncertain-grid paths plus ZIP proposed for
publication, no loose original dependency overwrite. No registry/MCP/deployment claim.
