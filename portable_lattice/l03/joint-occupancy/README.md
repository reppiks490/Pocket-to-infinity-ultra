# L03 V3-C — exact conditional joint occupancy constraints

A bounded fixed offline solver for explicit jointly required and prohibited
expected UTC **grid points**, at the original unconstrained maximum distinct
occupancy. L03-A proves maximum matching and per-bucket marginal status;
L03-B sharp minimum/maximum conditional full assignment permits sharing.
Neither says whether several otherwise individually attainable bucket
constraints can hold simultaneously. This is hypothetical combinatorics,
not actual observation timestamps, actual occupancy, a reconstructed
measurement, physical time-bin overlap, source completeness or probability.

From verified extracted ZIP root:

    python -I -B portable_lattice/l03/joint-occupancy/joint_occupancy.py < portable_lattice/l03/joint-occupancy/example.json
    python -I -B portable_lattice/l03/joint-occupancy/test_joint.py -v

Request exact keys grid_request (original A/B start/end/step_seconds/
observations object), required_bucket_indices, prohibited_bucket_indices.
Indices are exact nonnegative integers inside the actual declared grid,
zero-based, unique across both arrays, no overlap, up to eight total.
Each can be empty; neither auto-infers observation presence. Grid points
are start+j*step strictly before end, only eligible when point lies within
a declared half-open observation range. Unique nonblank synthetic IDs
and canonical UTC second strings; all inherited A/B validation,
combined 256KiB raw/canonical input, max 6 observations and max 12 grid
points in this tool. Duplicate JSON keys, real/nonfinite numbers, lexical
negative zero, invalid Unicode/shape or caps refused; exit 2 sanitized
stderr JSON, no partial stdout. Exact upstream CLI deadline 30 seconds.
Output cap 4MiB.

Actual pinned B producer recomputes A's original matching/cover proof and
conditional bound certificates. This wrapper independently checks A's
maximum matching edge legality, distinct endpoints, equal-cardinality
cover, every edge covered, and exact canonical A receipt digest.
A's matching cardinality is still explicitly labeled partial if any
observation has no feasible point. In that case full assignment model
is infeasible, full assignment count 0, no maximum occupancy or query
possibility counts, no witnesses or minimal incompatible literal subsets:
an unavailable model is not reported as a zero-support constraint query.
No observation is silently discarded. No observations means one empty
full assignment at occupancy zero (even on empty grid).

Exact mask DP tracks counts of ordered full assignments for every
reachable set of occupied bucket indices, together with lexicographically
least feasible bucket-index sequence in original observation order per
mask. Each next observation chooses one allowed grid point, possibly
already occupied. Count conservation = product of feasible-set sizes.
At most 2^12=4096 masks, exact assignment count at most 12^6=2,985,984;
no enumeration of that many full assignments in production. Min/max
mask cardinality must exactly agree with actual B bounds and max=A
matching cardinality. Only masks at the **original** maximum feed
query counts; no lowering maximum or picking preferred actual times.

For every maximum mask, compute which explicit required/prohibited
literals it satisfies; aggregate exact counts to all literal subsets
(<=2^8). Report full and maximum assignment counts, number of distinct
maximum occupied masks, joint satisfying count, individual counts and
deterministic hypothetical assignment witnesses. Classification
feasible iff at least one maximum assignment satisfies conjunction.
Every inclusion-minimal zero joint support literal subset is found
exactly, with explicit drop-one subset counts and deterministic actual
hypothetical witnesses for all immediate proper subsets. These positive
witnesses make the minimality falsifiable. If all individual literals
attainable yet conjunction impossible, report this explicitly.
This is assignment counting under supplied choices, not a weighted
model, statistical likelihood, actual timestamp or inference.

Exact falsifier: observation0 range [0,2), observation1 range [2,3).
Maximum occupancy 2; required buckets 0 and1 individually each appear
once among two maximum full assignments, but cannot appear together.
The one minimal incompatibility is require0+require1; each drop-one
witness has one qualifying full assignment. Prohibiting forced bucket2
also makes any original maximum infeasible (a singleton minimal core).
Independent direct Cartesian tests include 80 seeded tiny requests,
partial injective matching oracle, no observations and off-grid/outside,
shared bucket duplication, multiple minimal cores, literal permutations,
6×12 exact combinatorial counts, raw invalid/cap cases, actual producer
stdout digest, all three same-length benign altered and missing source
refusals before activation. Generated controls are not extra methods.

Trust boundary: 3 hardcoded exact local relative source paths and exact
byte sizes/SHA pins rechecked with bounded size+1 read before activating
any dependency. Only verified same in-memory bytes staged into isolated
private temporary directory, then literal Python -I -B B CLI invocation
with sanitized environment; B independently binds exact A and original
root bytes. No caller-selected code/path, dynamic dispatch, provider,
install, registry, MCP, deployment or altered original dependency.
Trusted interpreter/stdlib/OS required; not sandbox.
