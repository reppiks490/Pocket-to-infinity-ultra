# L06-V3-C — explicit availability-completion frontier robustness

Fixed offline sensitivity of complete-case support and Pareto status under caller-declared
hypothetical availability of nominated genuinely unobserved cells. Distinct from single
snapshot L06-A and supplied before/after L06-B stability. No actual availability, actual
selection, imputation, likelihood, population inference, row identity, source completeness,
or correlation inference. All enumerated Cartesian availability possibilities are a
caller-declared conditional set, not probabilities or an assertion actual states independent.

Input exactly snapshot (original L06-A required_columns/candidates/strata envelope),
snapshot_sha256 (SHA256 canonical sorted-key compact ASCII JSON of exact supplied snapshot),
uncertain_cells. Each nomination exactly stratum_id, row_index (zero-based literal
supplied row position), column, baseline_state ("absent" or "null"), allowed_states
(exact ["unavailable","available"]). Only selected required/candidate columns, existing
stratum and row, and genuinely absent/null cells matching supplied baseline state permitted.
Known observed values cannot be nominated; unknown or duplicate cell, wrong state or allowed
states refuse AVAILABILITY_GATE; mismatched full snapshot digest refuses SNAPSHOT_BINDING.
All original row fields validate through actual original L06-A, including unchosen columns.
Indices refer to the supplied snapshot only, never inferred entity identity.
Absence versus explicit null recorded separately in actual baseline report and nomination.
No change to the exact original supplied snapshot.

Bounds: six nominated cells (64 availability masks), six candidate columns (64 subsets),
four strata, 128 combined rows, 512 KiB raw input, 4 MiB output. Additional work bound
completion_count × subset_count × max(1,row_count) <=262144; higher work refuses WORK_CAP.
Inherited original column/field/exact scalar bounds, duplicate JSON keys and malformed data
refuse INVALID_INPUT. Every failure exit2/no partial stdout.

Order nominations by (stratum_id,row_index,column); bit i of mask means the corresponding
cell hypothetically available; unset leaves its exact original absent/null state.
Mask zero is baseline. For every mask, actual pinned original L06-A runs on that conditional
availability state, using an ephemeral nonnull boolean solely as synthetic indicator of
availability for original support calculation, not a guessed data value. No hypothetical
row or replacement value emitted or retained outside the local computation. Original A
validates all rows; independent direct row-count oracle derives support from actual original
presence/non-null or nominated available bit (without using substituted row values).
Independent pairwise dominance oracle checks all actual feasible counts and all
per-cardinality/global nondominated subsets with exact cost and stratum support vector.
Per-cardinality minimizes optional cost and maximizes all stratum support; global adds
maximization of cardinality. Strict improvement required, equal-objective distinct ties
preserved. Actual frontier digest and feasible/card/global counts retained for every mask;
exact full original actual baseline frontier preserved.

For each optional subset: baseline support, exact min/max support by literal stratum order
and mask attaining each endpoint (endpoints separate, not a joint support claim).
Feasibility/per-cardinality/global nondominance across all masks: exact count, always/
sometimes/never; separately denominator of feasible masks and status conditional among
feasible masks, null if none. Positive witness mask, negative witness mask and feasible
negative witness mask if attainable, distinguishing infeasible from dominated. These counts
are mask combinations, not probabilities or distinct datasets. No recommended subset.

Exact fixture a has x support2, y support0 despite aggregate support2 meeting summed minima2;
named y stratum fails. Nominated absent a/y cell could make a feasible, nominated null a/y
on required-missing row does not affect complete-case support. Four masks; a support
[2,0]..[2,1], feasible/nondominated in 2/4; b fixed feasible all4 but per-cardinality
nondominated only2/4 because a dominates it when available. Empty no-nomination baseline,
zero/positive threshold empty strata, typed nonnull false/zero/empty string and exact ties.

20 actual test methods / one fixed CLI fixture, 40 deterministic independent tiny snapshot
completion oracles, 64 masks×64 subset boundary, work cap refusal, exact absent/null baseline,
duplicate/mismatched/known/unknown nominations, input/JSON cap, no fabricated row output,
dependency tamper and disposable benign timestamp-valid root cache ignored. Four representative
red tests before CLI existed; added feasible-negative witness test red then green; no full
project TDD claim. Oracle checks actual support bounds and every status witness, includes
independent direct masks and exact dominance. Controls not extra test methods.

From fresh extraction:
  sha256sum -c portable_lattice/l06/availability-robustness/SHA256SUMS
  python3 -B portable_lattice/l06/availability-robustness/test_robustness.py
  python3 -I -B portable_lattice/l06/availability-robustness/availability_robustness.py < portable_lattice/l06/availability-robustness/example.json

Original exact L06-A #124 archive at commit 9f9b6accc21924cc862192601f10acd22c244013,
Git blob 03a2687a2c6ade4712daa81a9d3178509436773f SHA256
5e95ceadb6fe5781f5ea2fc2e10ee83aec6b0c09af7ed66c23b0220abab613c3.
Both fixed literal source buffers bounded byte length+SHA verified before activation,
compile same outer A bytes, original A itself compiles its same verified sibling root
buffer, no caller path selection, bytecode cache or import search. Trusted entrypoint,
interpreter, stdlib and OS required, not sandbox. Original exact dependency embedded only,
no loose overwrite, native exposure, registry, merge or deployment.
