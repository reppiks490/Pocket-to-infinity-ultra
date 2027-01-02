# L12-V3-A — explicit baseline-roster sharp repeat-observation bounds

Fixed offline declared panel accounting, not actual retention/dropout or an estimator.
Input: baseline_roster (unique IDs explicitly supplied as the baseline population),
later_waves (unique ordered declared later waves), selected_waves (nonempty ordered
subsequence), records (each exactly id, wave, eligible bool, observed bool).
No baseline participation is inferred from the records; the roster is supplied as a
fixed denominator by definition. Rows outside the roster, unknown waves, duplicate
rows/labels, contradictory observed-but-ineligible, invalid types and over-cap inputs
refuse. All records, including those in unselected waves, are validated by the exact
original L12 audit. Limits: 64 roster IDs, 16 later waves, 8 selected waves, 1024 records,
128-byte nonblank labels, 512 KiB raw input, 4 MiB output. Empty baseline is valid.

Four stated observation states:
- O supplied eligible and observed
- M supplied eligible and missing
- I supplied ineligible (and not observed)
- U no supplied record: unknown eligibility/observation state, not proof of absence

Hypothetical completion model: each unknown U may independently be O, M, or I.
Known O/M/I remain fixed. No assumptions about membership change, temporal persistence,
correlation, missingness mechanism, actual source completeness or likelihood. The model
is a partial-identification sensitivity calculation, not an imputation; completions
are synthetic attainment witnesses, never actual observations. Continuous refers to
selected-wave prefixes only, not unselected declared gaps.

For every selected-wave horizon:
- repeat: observed at this wave; eligibility denominator is eligible at this wave.
- by_horizon: observed at least once across selected prefix; denominator eligible at least once.
- continuous: observed at every selected prefix wave; denominator eligible at every prefix wave.

Each metric reports sharp min/max count over the fixed baseline roster, exact rational
fraction of the fixed roster (null when roster empty), endpoint completion witnesses,
and separate exact min/max **eligibility-conditioned ratios** over completions with
positive denominator. No normalization or assumption that the eligibility denominator
is fixed. Also report whether a zero denominator is feasible, with a zero-denominator
witness; if all denominators must be zero, conditioned bounds/witnesses are null.
Undefined is not zero and is not removed from the possible outcomes silently.

Proof: each ID's numerator/denominator contribution is one of (0,0), (0,1), (1,1).
Dynamic programming over at most three reachable contribution states per ID per prefix
constructs one explicit state-vector witness for each option; options across IDs are
independent under the stated model. Count minimum prefers failure, then zero, then
success; maximum prefers success, then zero, then failure. These same choices minimize
and maximize the ratio when denominators are positive: adding a failure cannot raise a
ratio, adding success cannot lower it, and zero does not change it. If the minimizing
choice has zero denominator, there can be no available failure, so any positive
denominator completion must have ratio one; pick a success if possible. Symmetrically,
if maximizing denominator is zero choose a failure if possible, yielding zero. If no
nonzero option exists no defined ratio exists. Denominator zero is possible exactly when
all IDs permit (0,0). Endpoint witnesses include all fixed/filled ID state strings for
the prefix, letting an independent consumer check every completion and count.

Exact fixture roster five: OMO/OIO/OUO/UUU/MMM across three selected waves.
At final horizon repeat and by-horizon count [3,4], roster fractions [3/5,4/5],
eligible ratio [3/5,4/5]; continuous [0,2], roster [0,2/5], eligible ratio [0,1/2].
Unknown, missing, ineligible, return, empty roster and contradiction cases separately
exercise undefined ratios and continuity distinctions.

20 actual test methods; 16 exhaustive two-wave one-ID vectors and 80 seeded tiny cases
(up to two IDs and three waves); oracle enumerates all O/M/I completions independently,
compares exact extrema, undefined denominator status and *every* witness attainment.
Controls not additional test methods. Other tests: 64×8 boundary, over cap, selected
order, skipped-wave semantics, dependency tamper and disposable benign timestamp-valid
cache marker ignored. Four representative tests red before CLI existed; corrected
test-only copy alias for selected/declared wave lists, full suite green; no full-project
TDD claim.

Use from fresh extracted source capsule:
  sha256sum -c portable_lattice/l12/roster-retention-bounds/SHA256SUMS
  python3 -B portable_lattice/l12/roster-retention-bounds/test_retention.py
  python3 -I -B portable_lattice/l12/roster-retention-bounds/retention_bounds.py < portable_lattice/l12/roster-retention-bounds/example.json

Exact dependency original attrition.py #139 commit 9aeae1ee1ce40f7555213b8cb2e8058ae4eee175,
Git blob 293130072bd9e0c9f5b5d7aa350657fd004d8f83 SHA256
036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427. Read fixed sibling once,
bounded <=65536 bytes and exact hash, compile/activate same verified bytes in private
module namespace (no second file read/cache/path search). Trusted entrypoint, interpreter,
stdlib and OS required, not a sandbox. Synthetic only; no generic dispatch, registry,
MCP, live system or deployment. No loose original dependency overwrite proposed.
