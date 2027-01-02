# L20-V3-E: fixed conditional survey/roster/dependency-lock preview

Three **actual** reviewed families (L10, L12, L11) on compatible synthetic
literal IDs and wave order. This is a fixed chosen composition, not generic
dispatch, joined 19-family acceptance, source truth or production adoption.
L11 is invoked only if explicit L10 threshold feasibility is available and
the exact L12 roster/known-state evidence and independent oracle agree. An
infeasible or undefined-only threshold returns a diagnostic with no L11 audit
and no partition receipt/preview. A mismatched input/receipt refuses entirely.

Input exact threshold, retention, partition, upstream_receipts.
- threshold: original L10 joint-feasibility request, fixed metric
  eligible_nonexcluded_recorded_response (all eligible denominator, invited
  partial/complete numerator). Other metric scopes intentionally refuse.
- retention: original L12 roster-retention-bounds request. Baseline roster
  literal ID set identical to L10 roster; both later_waves and selected_waves
  equal L10's two literal wave IDs in their declared order.
- partition: original L11 dependency-locked-split request, explicit one
  record_id per same roster ID, caller-declared group_id, edges, salt,
  positive weights and optional complete legacy assignments. No inferred
  group or identity links. Malformed graph refuses on actual L11 call.
- upstream_receipts: exact threshold_sha256 and retention_sha256, lowercase
  SHA256 of each actual full producer result canonical JSON. Recomputed
  before comparison; receipt digest not proof of authenticity. Canonical
  is sorted keys compact JSON ensure_ascii=True and no terminal LF.

Adapter: only known-eligibility L10 rows become exact L12 records:
eligible plus invited partial/complete=>O; eligible other=>M; ineligible
=>I (not eligible-observed; does not deny recording outside eligible scope).
Require the caller's L12 records exactly match those known states. A reported
L10 explicit-unknown eligibility row and an unreported survey row both have
no L12 known-state record, but separate counts distinguish them. L12 U only
means unreported in L12's supplied known-state records, not survey absence.
L10 assignment space couples only explicitly shared unknown eligibility and
never imputes survey-unreported roster records. L12 model independently
allows O/M/I for its U; it is larger and its whole-roster and eligible-ratio
denominators remain distinct. No equality of entire model spaces assumed.
No assigned actual eligibility or inferred ID. Mixed undefined and satisfying
L10 assignments may permit conditional preview but undefined count retained.

Independently enumerate explicit L10 eligibility bits, verify both defined
denominator counts, threshold conjunction counts, per-constraint counts,
undefined breakdown and actual satisfying witness count/rates. Enumerate all
bounded L12 U completions to verify roster count/fraction bounds and eligible
ratio/undefined bounds for all three modes at both horizons. To prove a
positive L10 satisfying witness is compatible with L12 U, use exact known
states and its hypothetical reported-unknown bits, and model otherwise
unconstrained survey-unreported U as I solely as an existence witness.
Recompute both eligible counts/rates and check L12 repeat eligible bounds.
Never emit a completed eligibility assignment. No comparison to whole-roster
fraction as if it were same denominator. The third actual L11 audit supplies
prospective dependency-locked partition preview; independent BFS connected
components, exact component IDs and weighted digest assignments verify all
before/after supplied roster record assignments. No actual split, training or
statistical independence claim.

Output exact input/adapter/receipt SHA256, separate known/unknown counts,
L10 conditional feasibility and L12 full roster/eligible bounds summary,
conditional rate compatibility and L11 prospective receipt only when
available. Coverage counts actual invoked family audits, not module load.
No hidden integration claim. All eight fixed literal exact source pins
preflight before activation; three reviewed root modules compile from held
verified bytes. Each original root independently verifies its own nested
literal dependency bytes before compiling those same bytes; no caller code,
arbitrary dispatch, registry or bypass. Recommended isolated Python -I -B;
not a sandbox for hostile interpreter/stdlib or arbitrary files.

Bounds: raw input 1MiB inclusive, output canonical JSON 4MiB, roster <=12,
exact two waves, <=8 L12 U cells, <=8 L10 unknown bits, inherited original
source constraints. Diagnostics on incompatible input are exit2 stable
sanitized stderr, no stdout. A threshold blocked diagnostic is exit0 with
null preview/partition receipt (not success of consumer). Distinguish
understanding/verification from authorization to partition data.

Claim #1 8253554852, PR #150 reviewed parent
d7876c2d5df98194f5af9cddff3cefa3ead88b28. SOURCE_PINS.json records exact
eight reviewed immutable Git blobs and source digests. 16 actual test methods,
20 seeded compatible threshold/partition controls; two exact fixed fixtures
(feasible/withheld), both fixture source producer receipts derived by
actual standalone reviewed CLI. Red missing CLI observed; one early cap
test setup shared list alias corrected before final full suite. Negative
tests stale receipts, contradictory known, unknown and unreported distinctions,
mismatched literal roster/wave, incompatible metric denominator, undefined-only
and impossible threshold gate, invalid L11 graph not invoked on blocked gate,
mixed undefined positive witness, exact raw bound and U cap. No repeated credit.

From fresh extraction root:
  sha256sum -c portable_lattice/l20/compositional-acceptance-v1/slice-e/SHA256SUMS
  python3 -B portable_lattice/l20/compositional-acceptance-v1/slice-e/test_slice_e.py
  python3 -I -B portable_lattice/l20/compositional-acceptance-v1/slice-e/slice_e.py < portable_lattice/l20/compositional-acceptance-v1/slice-e/example.json | cmp - portable_lattice/l20/compositional-acceptance-v1/slice-e/example.expected.json
  python3 -I -B portable_lattice/l20/compositional-acceptance-v1/slice-e/slice_e.py < portable_lattice/l20/compositional-acceptance-v1/slice-e/example.withheld.json | cmp - portable_lattice/l20/compositional-acceptance-v1/slice-e/example.withheld.expected.json

Untouched verified dependencies included inside capsule only, no loose
dependency overwrite. No native, registry, external, host, deployment or
actual execution claim outside this offline synthetic composition.
