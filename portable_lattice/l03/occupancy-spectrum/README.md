# L03 V3-D: exact conditional occupancy-cardinality spectrum

Count-only mathematical extension of L03-C's fixed original maximum joint
constraint feasibility. This tool does not change the original maximum,
pick a preferred occupancy or assignment, estimate actual timestamps,
physical occupancy, source truth, completeness, or probabilities. Grid
points are expected UTC instants, not enclosing intervals. Sharing a point
is allowed in the hypothetical full assignment model.

Run from verified extracted source ZIP root:

    python -I -B portable_lattice/l03/occupancy-spectrum/spectrum.py < portable_lattice/l03/occupancy-spectrum/example.json
    python -I -B portable_lattice/l03/occupancy-spectrum/test_spectrum.py -v

Same exact request as V3-C: grid_request (fixed A/B start/end canonical UTC
second strings, step_seconds integer, observations unique nonblank IDs and
positive-width half-open earliest/end_exclusive ranges), required_bucket_indices,
prohibited_bucket_indices (disjoint exact unique valid integer indices,
at most 8 total, each may be empty). Inherited <=6 observations, <=12
expected grid points, 256KiB raw/canonical input and 4MiB output. Strict
duplicate keys, lexical negative zero, real/nonfinite numeric tokens,
malformed/invalid Unicode or cap refusal. Each literal fixed producer
deadline 30 seconds. Invalid/mismatch yields exit 2 sanitized error and
no partial output.

Actual reviewed C is called with unchanged exact user request and actual
B independently called on same grid request; require C's original B
stdout hash to match the separate B raw stdout and exact A canonical
receipt digest. Preserve C's original classification, full assignment,
fixed maximum assignment, unique occupied-mask and joint assignment counts,
and individually attainable but jointly impossible flag, independently
verified. Report exact C/B stdout hashes and A matching/vertex-cover
digest, not assignment witness data. Independently reconstruct every
expected UTC grid point and eligible edge from validated timestamps and
compare actual A graph. If any supplied observation has empty feasible
set, conditional full model unavailable, no cardinality spectrum or joint
count (null), not dropped observation or zero-support query. No supplied
observations gives one empty assignment at occupancy zero, including
empty grid.

Independent algorithm (not the earlier observation-mask DP):
For every grid subset S, F(S) = product over observations of number of
eligible points in S. This counts assignments whose occupied set is
contained in S. If G(T) is exact occupied-set assignment count, then
F(S) = sum_{T subset S} G(T); subset Möbius inversion subtracts counts
along each containing bit to recover every G exactly. Empty product one;
all recovered counts nonnegative and sum equals product of feasible-set
sizes. At most 4096 masks and 12*4096 simple inverse updates; total possible
assignments upper bound 12^6 = 2,985,984, not brute enumerated in production.
Aggregate G by exact occupied-set cardinality, then separately filter
required/prohibited literals for same counts. This computes whole histogram
0..min(observations,grid points) including exact zero cells, independent
and constrained counts and their difference. Cross-check unconditional
extrema with B and matching cardinality, full count, distinct maximum
masks, maximum count, constrained maximum count, each marginal at maximum
with actual C. Fixed maximum classification is never overwritten.

Report both attained cardinalities and every unattained cardinality
within declared cardinality domain, interior gaps (unattained strictly
between first/last attainable count; [] when no support), eliminated
cardinalities among original feasible support after conjunction.
Classification distinguishes feasible_at_original_maximum,
feasible_only_below_original_maximum, no_joint_assignment, or
conditional_model_infeasible. A lower feasible cardinality is descriptive
mathematics, **not recommended**. Counts count hypothetical distinct full
assignments of supplied observation IDs, not distinct masks, weighted
likelihood, or actual occurrences. No assignment witness is emitted.

Falsifier: two distinct observations with identical [0,3) ranges.
Original maximum2, each require0/prohibit1/prohibit2 individually attainable
at maximum. All together impossible at maximum; exactly one full
assignment satisfies all three at cardinality1. Unconstrained histogram
0:0, 1:3, 2:6; constrained 0:0, 1:1, 2:0. Another case prohibits a
forced bucket at original max while lower occupancy remains possible.
Independent direct Cartesian tests include 60 seeded tiny cases and
analytic onto-function count at 6×12 bound, sharing/disjoint ranges,
empty/off-grid, nonaligned half-open grids, no preference/witness output,
exact C/B stdout parity and all four altered/missing dependency refusals.

Trust boundary: four exact source paths with hard-coded byte lengths/SHA256,
all checked bounded size+1 reads before any dependency executes. Stage
only same verified bytes in fresh private temporary directory; literal
fixed -I -B CLI C/B, reduced environment. Nested C/B independently
perform own exact source checks. No request-selected executable,
generic dispatch, unknown code, network, install, provider, registry,
native host, or deployment. Trusted host/interpreter/stdlib required,
not sandbox. Original files embedded only in standalone verified ZIP,
not loose alterations. Synthetic only.
