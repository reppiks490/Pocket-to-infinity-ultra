# L03-V3-F — exact regional occupied-point joint support

Fixed synthetic mathematical consumer of L03-V3-E overall occupancy run
topology and V3-D cardinality spectrum. Unlike E's position-independent
overall run shape or C's fixed maximum literals, this answers joint occupied
point counts in 2–4 explicit disjoint named regions at the caller's explicit
cardinality. Counts are hypothetical full assignments of named supplied
observations to one feasible grid point each; sharing allowed. No actual
point placement, selected mask/assignment, duration, time likelihood,
physical observation, coverage confidence, probability, source truth,
recommended regional allocation or external action.

Exact request {topology_request,topology_stdout_sha256,windows}.
topology_request is exact original E request spectrum_request, expected
spectrum_stdout_sha256 and caller integer cardinality; topology_stdout_sha256
raw actual E canonical sorted compact ASCII JSON stdout SHA including LF.
Actual E recompute and caller digest, actual D separately with unchanged
spectrum_request+SHA and actual B on original grid_request; verify exact
E↔D↔B stdout receipt links and A graph digest. Independently reconstruct
canonical UTC grid points and feasible edges from literal observation
half-open ranges and check every actual A grid point/edge/ID.
Original D/E strict literal required/prohibited index conjunctions fixed;
cardinality unchanged. No inferred alternatives or chosen lower k.

Windows exactly 2–4 objects {window_id,start_index,end_index_exclusive}.
Distinct nonblank valid UTF-8 names ≤128 bytes, no Unicode Cc/Cf/Cs/Zl/Zp.
Nonempty half-open integer index ranges on ordered expected UTC points:
0≤start<end≤grid point count, disjoint ranges (touching allowed).
Caller order preserved, not sorted for output vector semantics; validation
sorts bounds only to check overlap. No grouping by guessed time windows,
no continuous duration geometry. Empty grid cannot contain two valid nonempty
regions; refuse invalid regional request. Outside nominated regions is an
explicit last coordinate; when union covers whole grid outside width0 and
count always0. Names scoped to caller windows and separate outside kind is
not a name collision. Exact counts use distinct occupied grid points, not
number of observations assigned to a region.

Independently enumerate every full labeled observation Cartesian tuple of
eligible grid point bits (fixed maximum 12^6=2,985,984), fold to exact occupied
set and count multiplicity. Different counting route from D subset Möbius
inversion and E sequential occupancy DP. Internal masks/tuples never emitted.
Every D unconstrained/constrained/excluded cardinality histogram row and
full totals reconciled plus original fixed maximum counts/extrema/number
of possible max occupied masks. Reconstruct exact entire selected-k E
topology using independent Boolean run grouping and cross-check all joint
topology weights. Report topology digest, not selected masks or placements.

At exact requested cardinality k, group full assignment weights by ordered
vector of occupied point counts in caller window order + outside. All
positive unconstrained vectors included, constrained count can be zero,
excluded difference exact. Each vector sums to k and every window value
bounded by its point count. Sum vector weights equals original E selected
cardinality counts. Marginal support for each component (including outside)
reports exact positive support, min/max or null if no support, full count
weight distribution for 0..min(k,region size) including zero rows.
To expose why marginals cannot determine joint feasibility, enumerate
Cartesian product of individual positive marginal count supports and retain
only tuples summing to k that NEVER occur jointly (separate unconstrained
and constrained scopes). These are count tuples, not masks or assignments.
Exact missing tuples are not recommendation; fail/no supported tuple if model
unavailable; if zero support in valid model, marginal support empty/bounds
null, missing tuples empty, distribution exact [] or all selected-k
constrained zeros. Global model unavailable (any observation has no feasible
point) keeps joint vectors, marginals, impossible list and selected counts
null; separate from no_unconstrained_assignments and no_constrained_assignments
valid mathematical result. Empty roster with valid grid/windows gives one
empty assignment at k0 subject to explicit literals. No probabilities.

Falsifier: four expected points, three singleton nominated windows0,1,2,
outside3, requested k2. If two observations each [0,4), all six 2-point
combinations, twelve full assignments; if observation A [0,2), observation B
[2,4), four combos/four assignments. Every window AND outside marginal
support {0,1} identical. Yet second model cannot attain regional vector
(1,1,0,0) or (0,0,1,1) despite each component individually possible and sum2.
Fixture uses second model, exact two marginal-compatible-but-jointly-impossible
vectors and four joint vectors. No selected or recommended allocation.

Bounds inherited E/D/C/A: ≤6 observations, ≤12 expected points, ≤8 original
explicit literals, D≤256KiB canonical nested, E≤512KiB nested. New outer
raw/canonical ≤768KiB inclusive and output ≤4MiB. Full enumeration ≤12^6,
at most 4096 occupied mask states internal. ≤432 regional count tuples:
at most 5 disjoint components total point width≤12, product(width+1) at
most 4×4×3×3×3=432. Fixed 30s per reviewed E/D/B CLI; nested fixed original
producer limits. Duplicate JSON keys/malformed UTF8, decimal/exponent/-0
metadata, label/index/overlap/cap/receipt failure sanitized stderr exit2,
no partial output. Valid diagnostic exit0 is mathematical not observed
measurement or permission.

All six exact literal source path sizes/SHA preflight before activation.
Stage only same held bytes to fresh temp private directory; run literal
fixed E/D/B -I -B CLIs with reduced environment; E/D/B nested fixed
reviewed source closure. No user-selected executable/path, arbitrary
dispatch, network/install, live provider, registry/native/deploy.
Trusted interpreter/stdlib/OS required, not hostile-runtime sandbox.
Unchanged exact dependencies embedded only in standalone ZIP, no loose
dependency replacement.

From fresh extraction root:
```sh
sha256sum -c portable_lattice/l03/regional-occupancy/SHA256SUMS
python -B -m unittest -v portable_lattice.l03.regional-occupancy.test_regional
python -I -B portable_lattice/l03/regional-occupancy/regional_occupancy.py < portable_lattice/l03/regional-occupancy/example.json | cmp - portable_lattice/l03/regional-occupancy/example.expected.json
```
Eight new methods; 30 independent set-state dynamic-programming small
oracle scenarios, analytic full 6×12 weighted multinomial boundary including
actual 2,985,984 assignment enumeration, exact regional marginals and
joint missing vectors, actual E/D/B receipts and nonaligned grids, empty/
zero/unavailable and outside, malformed windows/labels/transport/
768KiB exact/+1, all six changed/missing dependency marker gate tests.
Repeated upstream work not extra unique credit.
Claim #1 8256571337, #109 exact parent f5d4fa065f889ffe3df303304aa5b5f39129e6c8,
observed main a353303aa621969524b840c0998b0d26e821f20d. Source-only,
no live data, installation, actual assignment, registry/merge/deploy.
