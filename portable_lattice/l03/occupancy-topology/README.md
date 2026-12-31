# L03-V3-E — exact conditional occupied-block and uncovered-run topology

Fixed synthetic mathematical consumer of actual L03-V3-D spectrum. D
counts all hypothetical full assignments by exact occupied-point cardinality;
C asks simultaneous literals at original maximum, B extrema, A matching.
Here a caller explicitly nominates a cardinality and receives a joint
shape-count distribution for that cardinality. No chosen mask/assignment,
preferred occupancy or topology, actual timestamp, physical occupancy,
duration, probability, observed gap, inference, ranking or external source
completeness. Distinct from static L19 coverage/dossier reports.

Request exact {spectrum_request,spectrum_stdout_sha256,cardinality}.
spectrum_request is exact original D envelope (grid_request, required/
prohibited bucket index lists). spectrum_stdout_sha256 is SHA256 actual
canonical D CLI raw stdout including trailing LF, not a trusted caller
count table. Cardinality exact integer 0..min(observations,expected points)
even if zero support or conditional model unavailable. D/B/A semantics:
expected ordered UTC instants start+j*step < end (nonaligned end allowed);
observation positive half-open range earliest<=point<end_exclusive; every
supplied observation chooses exactly ONE feasible point, sharing permitted.
No probability weights or hidden sampling. Required/prohibited indices
are disjoint caller literals, simultaneous conjunction. No extrapolation,
discarding off-grid observations, or selected source inference.

Actual reviewed D and separate B literal CLI outputs from held verified
source closure, D exact caller stdout SHA and D-recorded B stdout hash
matched; B's actual A receipt canonical digest matched and exact
grid/observation edges independently recomputed from literal UTC stamps,
checking all IDs/feasible indices and actual A grid timestamps. Then
sequential per-observation dynamic programming counts exact full
assignments by occupied-set mask: state initially empty with count1;
each eligible point extends mask by OR with its bit, adding multiplicity.
This is independent of D's subset Möbius inversion; no brute enumeration
of all assignments in production. Every D cardinality histogram row
(unconstrained/constrained/excluded), full and constrained totals, and
original fixed-max occupancy/assignment/distinct-mask counts and actual
maximum constraint count reconciled. Internal masks never emitted.

For requested cardinality group by JOINT exact topology tuple:
- occupied_blocks: number of maximal contiguous runs occupied in ordered
  grid point index sequence.
- leading_uncovered_points/trailing_uncovered_points: counts before first
  and after last occupied point.
- internal_uncovered_points: total uncovered points strictly between
  occupied points, summed over gaps.
- longest_internal_uncovered_run_points: longest contiguous uncovered run
  strictly bounded by occupied points on both sides (zero if none).
- longest_boundary_uncovered_run_points: max(leading,trailing), NOT sum.
All units are number of grid points, not elapsed seconds, not modeled
continuous coverage. At zero occupied points, leading and trailing both
null (no first/last occupied point), occupied blocks/internal uncovered
points/longest internal run all zero, longest boundary uncovered run
is entire grid count (zero for empty grid). No double counted uncovered
extent. At all occupied points, internal and boundary runs zero.
Counts of full assignments, not merely distinct occupied sets: multiple
distinct assignments of observation IDs with same topology add multiplicity.
Only topology tuples with positive unconstrained count emitted; constrained
count may be zero (and excluded count difference exact). Counts reconcile
chosen D histogram row. No selected occupied mask, path witness, observation
ID list or inferred placement emitted; explicit input literals and aggregates
are mathematical description, not privacy proof.

Conditional model unavailable if any observation has no feasible point:
topology_distribution and selected_cardinality_counts null, not zero support.
Zero observations yields one empty full assignment even on empty grid.
Otherwise classification available if constrained count >0, no_constrained_assignments
if unconditional count >0 but conjunction eliminates all at requested k,
no_unconstrained_assignments if unconditional support is exactly zero.
The latter emits [] and exact zero counts; when only constrained support
zero, unconditional classes still emitted with zeros. Preserve original
D classification, entire categorical cardinality histogram, and C fixed
maximum report without selecting or recommending lower occupancies.

Limits: inherited D/C ≤6 observations, ≤12 points, ≤8 distinct required/
prohibited literals, nested D input ≤256KiB raw/canonical, original bounded
UTC/ID syntax. Outer raw/canonical ≤512KiB, output ≤4MiB, exact count states
≤4096 and DP transition updates ≤6×4096×12=294912; ≤4096 topology classes.
Upper full assignment count 12^6=2,985,984. Distinct numeric metadata
strict duplicate JSON keys, integer token lexical -0/float/exponent/nonfinite
refused, UTF8 strict. Fixed producer deadlines 30s; any malformed, invalid,
mismatch/cap or dependency failure yields sanitized stderr and exit2 with
no partial stdout. Valid diagnostic exit0 not acceptance of a chosen route.

All five exact literal source paths size/SHA preflight before activation.
Stage only same held bytes in fresh temporary directory. Fixed D/B -I -B
CLI, minimized environment (PATH default, locale C, UTC). Nested original
D/B/C own reviewed exact loader checks; no user-selected executable,
dynamic dispatch, provider, network/install, native registry or deployment.
Trusted interpreter and stdlib/OS required, not a sandbox. No loose
dependency overwrite; exact source copies only in this standalone ZIP.

From fresh extraction:
```sh
sha256sum -c portable_lattice/l03/occupancy-topology/SHA256SUMS
python -B -m unittest -v portable_lattice.l03.occupancy-topology.test_topology
python -I -B portable_lattice/l03/occupancy-topology/topology.py < portable_lattice/l03/occupancy-topology/example.json | cmp - portable_lattice/l03/occupancy-topology/example.expected.json
```
Actual fixture two distinct observations each [0,4) range on four points,
requested occupancy2, require0, prohibit3: 12 unconstrained full assignments
(6 contiguous occupied block, 6 separated), 4 constrained (2 each),
8 excluded. Same occupied count but internal gap differs. Eight new methods,
40 independent direct Cartesian tiny cases, independent run-grouping
oracle and analytic 6×12 all cardinalities via onto counting + k6 topology
via combinations×6!, empty/unavailable/zero, nonaligned terminal boundary,
actual D/B CLI SHA and exact fixed maximum, malformed and wire cap, all
five changed/missing dependency controls. Repeated actual upstream evidence
not new unique method credit. Claim #1 8255861918; #109 exact parent
0166eec2090c6375ba029c52b5f7fa453c3ee34f, observed main
0bcc074ff0f2324b7a62b0a78949816978a2679d. Source-only, no registry/native,
installed, external writes, actual assignment or deployment.
