# L03-V3-G — paired occupied-set and labeled assignment support

Fixed offline mathematical comparison of two explicitly supplied finite UTC
grid scenarios. Same exact ordered roster IDs and same start/end/step,
different caller-declared feasible ranges or required/prohibited occupancy
literals permitted. Not identity inference, actual assignment, likelihood,
duration, representative data, confidence, source truth or completeness.
No recommendation or chosen assignment. The roster equality is literal
caller input identity only, not independently verified real identity.

Request exactly {old,new,cardinality}; each side exactly
{spectrum_request,spectrum_stdout_sha256}. The spectrum request is the
original D request (grid_request, required_bucket_indices,
prohibited_bucket_indices), digest of actual compact sorted ASCII JSON
stdout including LF. Same nominated integer k on both sides, 0 through
min(grid points, roster size). Same exact grid metadata and observation IDs
in same caller order, even if grid point set could coincide under different
metadata. No inferred matching, no auto-order alignment. Both D receipts
recomputed and hash bound, both B receipts recomputed and linked, actual
A grid/edges independently reconstructed exactly. Output only receipt and
grid/ordered-roster digests, counts and statuses; no IDs, actual placements,
raw observations, selected masks or assignment witnesses.

Per-side integer DP over occupied sets: each labeled observation contributes
one feasible point. Count multiplicity for each resulting occupied set.
Check every D cardinality histogram row, full assignment conservation,
maximum count, number of distinct maximum sets and minimum/maximum bounds.
Select exact caller k and corresponding literal-constrained states. Old/new
support overlap counts distinct occupied sets with positive weights in both.
Old/new assignments on common sets count all side-specific labeled tuples
whose occupied sets lie in that overlap, which need not be shared tuples.
For true shared labeled tuples run a third independent per-observation
intersection-edge DP and enforce conjunction of both sets of literals at
same k. This is exact because a labeled tuple satisfies both edge models
iff every coordinate belongs to both corresponding edge lists and its
occupied set satisfies both literal conjunctions. Each shared tuple counted
once; sharing points allowed. Verify per-set shared count cannot exceed
either side, and common totals plus side-exclusive totals conserve support.
All counts exact integers, not frequencies or probabilities.

Fields: common/old-only/new-only occupied sets, old/new assignment count
on common sets, common/old-only/new-only labeled assignments, total counts
per side, and number of occupied sets supporting at least one common
labeled tuple. No internal mask or tuple emitted. Valid feasible models
with zero satisfying assignments yield exact zero counts, distinguished
from any side that has an observation with no feasible point at all:
conditional_model_infeasible, paired=null, side unavailable selected counts
null, valid other side individually retained. Empty roster yields one
empty tuple when k0 and literals permit, even empty grid. Contradictory
literal conjunction across sides yields zero shared assignments, not
a malformed request (each original D side must independently validate).

Falsifier: grid two points, roster A,B. Old forced A→0/B→1 and new
forced A→1/B→0. Both support the same one occupied set, both have one
labeled assignment, both assign one to common sets, but ZERO common labeled
assignments; unchanged scenario instead shares its one tuple. The fixture
demonstrates this distinction. Prior F regional count vectors and E
topology only characterize within-scenario occupied sets, not whether
identical labeled full assignments can satisfy two declared scenarios.

Bounds: original D/C/B/A ≤6 observations, ≤12 expected UTC grid points,
≤8 required/prohibited literals per side. ≤4096 internal masks per DP,
≤12^6 full tuple weight, three DP passes, ≤6×4096×12 transitions each;
no full tuple enumeration in implementation. Each canonical D request
≤256KiB, outer raw/canonical ≤768KiB inclusive; final output ≤1MiB.
Fixed 30s timeout per literal reviewed D/B invocation. Actual D/B stdout
limited by original checked 4MiB cap (pinned programs). Strict UTF8 text,
duplicate JSON keys, decimal/exponent/-0 integer metadata, bad digest,
grid/roster mismatch, wrong fields or caps fail closed (exit2 sanitized
stderr and no stdout). No network/install, external path or executable
selection, unsafe dispatch, registry/native, deployment or merge.

Five exact reviewed sources literal length+SHA preflight before activation;
same held bytes staged privately, fixed D and B CLI paths in reduced
environment, nested fixed reviewed closure. No unreviewed source execution,
trusted interpreter/stdlib/OS required, not hostile-runtime sandbox.
Exact dependencies embedded only in the portable source ZIP, not loose
replacement of original producer paths.

From extracted root:
```sh
sha256sum -c portable_lattice/l03/paired-grid-support/SHA256SUMS
python -B -m unittest -v portable_lattice.l03.paired-grid-support.test_paired
python -I -B portable_lattice/l03/paired-grid-support/paired_grid.py < portable_lattice/l03/paired-grid-support/example.json | cmp - portable_lattice/l03/paired-grid-support/example.expected.json
```
Eight new methods including 20 independent seeded small Cartesian labeled
tuple set comparisons, counterexamples, conflicting literals, unavailable/
zero/empty, explicit roster/grid/transport/digest refusals, analytic exact
6×12 bound and 768KiB exact/+1, all five same-length benign marker and
missing dependency refusals. Repeated upstream execution not extra unique
credit. Claim #1 8257304412, #109 parent 521f5fae052b5c86fac3f9af46fbef88e4fe6c03,
main 4621cbe6a8ea23f735aaae3d8e8162be40285c66. Source-only synthetic evidence.
