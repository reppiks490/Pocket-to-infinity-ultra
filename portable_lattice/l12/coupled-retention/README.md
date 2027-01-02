# L12-V3-B — exact coupled-retention sensitivity under explicit eligibility equality

Fixed synthetic offline partial identification. Extends actual L12-V3-A's declared
baseline roster and selected-wave O/M/I/U state vectors with an additional *caller
declared hypothetical constraint*, not inferred. O eligible observed, M eligible
missing, I ineligible, U unreported unknown. Known cells fixed; each U otherwise
independently admits O/M/I, no actual dropout, eligibility, observation imputation,
source completeness, missingness mechanism or probability claim.

Input exactly panel (original L12-V3-A envelope) and equality_groups array.
Each group exactly group_id (unique nonblank UTF-8 ≤128 bytes) and cells, each exactly
id and wave, referencing a distinct genuinely-U cell at a selected wave of the supplied
roster. Each group 2..8 distinct cells, at most 16 groups, total selected U cells ≤8.
The equality is only of eligibility (O/M vs I); eligible O/M states may differ within
a group. Overlapping groups explicitly close transitively; two distinct group IDs
declaring the same membership are redundant constraints and do not multiply assignments.
Duplicate group ID (including conflicting mappings), duplicate cell in group, references
to known/ineligible/missing/observed cells, outside roster, unselected wave or invalid
group shape refuse COUPLING_GATE. All-U equality cannot logically contradict itself:
all nominated cells I is always an allowed option. There is no assumption about
unselected waves. Validate actual original panel upfront, including all unselected rows.

Inherited 64 roster IDs, 16 declared later waves, 8 selected, 1024 records, 512 KiB raw,
4 MiB output. Strict JSON duplicate keys/type/contradictory observed-but-ineligible
records/etc refuse INVALID_INPUT; no partial output. Empty roster supported.
For all selected U cells, construct disjoint equality connected components (singleton
components for uncoupled U). Component size m has exactly 1+2^m possible assignments:
all I, or each eligible cell independently O/M. Across components product is exact
completion count, checked against exhaustive component enumeration; max 3^8=6561.
Independent model has exactly 3^U selected completion count. Neither count is a
probability, weight, inferred state, nor count of actual observations.

For each selected-wave horizon and repeat/by-horizon/continuous metrics, exactly
evaluate every coupled full completion. Repeat observed/eligible at target wave;
by-horizon observed/eligible at least once in selected prefix; continuous observed/
eligible at all selected prefix waves. Independent exact L12-A audit performs
original roster/state accounting and count/ratio envelopes. Independently convolve
its exact per-ID contribution options to recover all attainable (observed,eligible)
pairs, compare envelope to actual A before reporting. Coupled support must be subset
of independent support. Report separate exact joint support pairs, excluded pairs,
sharp count/roster fraction and eligible-count endpoint bounds, conditioned ratio
bounds over positive denominators, and whether zero denominator possible. Empty roster
fixed fraction null; zero denominator explicitly undefined, not zero; if no eligible
positive completion ratio null. Full selected-wave hypothetical completion witness
for each coupled count and eligible-count endpoint, positive-denominator ratio endpoint,
and undefined witness if possible; full vector ensures coupling across future prefix
cells can be checked. No unconstrained/actual occurrence implied.

Exact fixture OM/OU/MU across two waves; equality between id1,w2 and id2,w2 (two U).
Independent completion count9, coupled5. Continuous eligible-conditioned ratio at
second wave shrinks [0,1/2] to [0,1/3]; exact independent joint pairs (0,2),(1,2)
excluded by equality. This is an explicit sensitivity counterexample, not actual
retention improvement. Roster count bounds remain tied where attainable.

19 actual test methods / one fixed CLI fixture; 70 deterministic tiny independently
exhaustive comparisons by brute 3^U assignment then filtering original group equalities
(no union-find in oracle). Verifies all independent and coupled joint support, excluded
pairs, count/eligible denominator/ratio bounds, every endpoint witness and undefined.
Additional disjoint/shared/transitive/redundant groups, invalid group mappings/known/unknown
cells, empty/zero, grouped8 U (257), ungrouped8 U (6561), nine U refusal, dependency
tamper and disposable benign timestamp-valid root cache marker ignored. Four representative
red cases before CLI existed, final suite green; no full-project TDD claim.
Controls not additional methods.

From fresh extraction:
  sha256sum -c portable_lattice/l12/coupled-retention/SHA256SUMS
  python3 -B portable_lattice/l12/coupled-retention/test_coupled.py
  python3 -I -B portable_lattice/l12/coupled-retention/coupled_retention.py < portable_lattice/l12/coupled-retention/example.json

Exact L12-A source archive #139 commit 32b1a2a941d36740f45c4c45a888fe83d924a7cb,
Git blob 0e3c8c8386ddfacef3084a3aa109caf9404aed33 SHA256
2891f4a07f0c8cbbd8826d819a0dca4dfb483c20eb471bde458fa7fa2433af55.
Both literal reviewed source buffers bounded length+SHA verified before activation,
compile exact outer bytes, original A itself compiles its exact same verified root
buffer. No input-selected source path, second-read cache or import-path activation.
Trusted entrypoint, interpreter, stdlib and OS needed; not sandbox. Embedded exact
source only, no loose original overwrite, native exposure, registry, merge or deployment.
