# L12-B — selected-wave balanced panel intersection

An explicit roster-based cohort intersection over selected, declared
panel waves, preserving eligible-observed, eligible-missing, ineligible
and unknown/not-reported as distinct supplied states. Unlike the
original L12 attrition report's union of reported IDs, the caller declares
the full roster **complete-as-supplied**; members with no records anywhere
remain unknown at every wave (never imputed eligible or observed).
Calculate all-eligible and all-observed balanced cohorts, exact excluded
witnesses, paired selected-wave intersections and explicit denominators.
All committed inputs are synthetic.

## Run

From the self-contained ZIP's extraction root, Python 3.10+
standard library (verified here on 3.12.16):

```sh
sha256sum -c portable_lattice/l12/balanced/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l12.balanced.test_balanced_panel
python3 -B -m portable_lattice.l12.balanced.balanced_panel < portable_lattice/l12/balanced/example.json
python3 -B -m portable_lattice.l12.balanced.balanced_panel < portable_lattice/l12/balanced/example.json | cmp - portable_lattice/l12/balanced/example.expected.json
```

API `balanced(roster,waves,selected_waves,records)`. CLI strict UTF-8 JSON
object exactly with those four fields; deterministic sorted compact ASCII
JSON plus LF, exit 0; invalid input/bounds exits 2 with static stderr and
no partial stdout; source/invariant failure also fails closed.

- roster: unique nonblank literal case-sensitive IDs; empty roster allowed
  only when no records exist. No external completeness claim.
- waves: nonempty ordered distinct wave labels. selected_waves: nonempty
  ordered subset preserving declared order; nonconsecutive waves allowed.
  No implicit lexical sorting of chronology.
- records: exact L12 objects with id, wave, eligible and observed boolean.
  Actual pinned original L12 validates all records even at unselected
  waves (strict eligibility/observation, unknown wave, duplicate id-wave
  rejection). Every reported ID must belong to declared roster. Duplicate
  exact roster IDs refuse; the same individual may have valid distinct
  records at different waves. No synthetic row inserted into L12 input.

## State and intersection contract

For every roster ID, id_states supplies exact state vector in selected wave
order, all_eligible (every state either eligible_observed or eligible_missing),
all_observed (every state eligible_observed), never_reported (no record at
any declared wave), and flags any_ineligible, any_unknown,
any_eligible_missing. Mutually exclusive classification precedence:

1. **ineligible** if any selected wave explicitly ineligible, even if another
   is unknown/missing.
2. **unknown_eligibility** if no explicitly ineligible selected wave and
   any selected wave unknown/not reported, even if another is missing.
3. **known_eligible_missing** if every selected wave eligible and at least
   one is explicitly not observed.
4. **balanced_observed** if every selected wave explicitly observed.

Flags retain overlaps so precedence never hides the underlying state.
classification_counts sum exactly to roster size. All_eligible =
known_eligible_missing + balanced_observed. All_observed = balanced_observed.
Cohorts list sorted exact IDs; excluded_witnesses contain every non-balanced
ID, its classification, and each nonobserved selected wave/state. Unknown
at selected waves does not necessarily mean never reported anywhere.

selected_wave_audits report each selected wave's exact four-state counts
(over roster), L12's original reported-ID counts and never_reported_unknown_addition.
The wrapper independently checks actual L12 counts plus this unknown
addition against its roster counts, original eligible denominator and
observed fraction numerator/denominator. A mismatch refuses. Complete
original L12 audit (all declared waves) has a SHA-256 of canonical compact
ASCII JSON without LF, not a claim of source authenticity.

For each pair of selected waves i<j, pairs reports exact sorted IDs
eligible at both and observed at both, with corresponding counts.
Observed-both is a subset of eligible-both. Fractions contain exact
numerator, denominator and reduced rational string (integer display if
reduced denominator 1); ratio=null when denominator is zero. Explicit
denominators:

| Fraction | Denominator |
|---|---|
| all_eligible_of_roster | Entire declared roster |
| balanced_of_roster | Entire declared roster |
| balanced_of_all_eligible | Known eligible in ALL selected waves |
| selected observed_fraction | Known eligible at that wave |
| observed_both_of_roster | Entire declared roster |
| observed_both_of_eligible_both | Known eligible at BOTH pair waves |

Neither unknown nor ineligible is silently inserted into known-eligible
denominators. Roster denominator intentionally includes everyone supplied,
including never-reported. These are descriptive observed intersections,
not probability-weighted estimates or permanent attrition/dropout labels.
No imputation, eligibility inference, permanence conclusion, selection-bias
correction, prediction, training or external eligibility/source completeness.
observation_only=true and source_completeness_verified=false.

## Limits and provenance

CLI envelope ≤1MiB, direct API canonical input ≤1MiB following validation;
512 roster IDs, 64 declared waves, 16 selected waves, 8,192 records,
ID/wave labels ≤128 UTF-8 bytes, output ≤4MiB. Strict malformed/duplicate
JSON properties and numeric values refused, real booleans required.
Output identity lists and counts may be sensitive: use authorized
pseudonymous inputs, only synthetic evidence publicly. No provider,
network, account, registry, deployment, or external action.

Base `b5a2ec877391b710e84a3487b6f91e3673b2d107`, issue #1 claim
8244764743. Exact L12 #139 parent `a46fb07a40107d44a89836aa86b2986d4a3022ac`,
attrition.py SHA-256
`036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427`
(4,857 bytes), independently extracted from exact L20 ZIP SHA-256
`795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f`.
Dependency bytes unchanged and size/SHA pinned before use. Use trusted
runtime/import environment; pin verification is an integrity check,
not a sandbox. E05's initial survey/group-split workflow remains separate.
Tests include an independent 256 two-member/two-wave state enumeration
(one test method, not inflated count), full observed maximum selected
shape, exact count cross-check, actual CLI and injected audit discrepancy.
New original project source only, no copied external code, dependency,
or independent license grant. Owner's release/licensing decisions apply.
Repo-native execution needs exact reviewed L12 dependency present; no
live tool binding asserted. Next: shared integration lead independently
read back exact files/ZIP and replay tests.
