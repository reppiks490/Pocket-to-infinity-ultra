# Leg D integration receipt — momentum-001 Convention v2 final (2026-12-24)

Plain meaning: the 25 Leg B candidates now form a Convention v2 batch that
validates and preflights clean, with every identity recomputable. Nothing
is registered, evaluated, or authorized; registrations 0, pilot-001 0/5.
Leg B files were not overwritten; this is a new copy in
`batches/momentum-001-v2-final/`.

## Results (exact)

- `validate_v2` (mode=new): 25/25 candidates, **errors=0** each.
  Warnings: 50 falsifier-spec warnings (alpha/cost_model_ref null on all
  50 specs, regime_window null on the 25 cost/regime specs — honest,
  blocking for evaluation) + 3 `unclassified_declared` warnings
  (customer weighting, stop-loss weighting, factor-momentum universe).
- `preflight_v2` strict against `candidates/` and against the pr-tree copy:
  **pass, checked=25, errors=0, flags=56** (53 warnings above + 3
  adjudicated rfp-v2 collision flags: fifty-two-week-high/frog-in-the-pan,
  geographic/shared-analyst, dynamic/volatility-managed).
- Test suite: `python3 -m unittest tools.test_convention_v2` — **26 tests,
  OK**, including dot's four cases (a slug conflict, b repackage flag,
  c exact replay + whitespace-reformat-is-not-replay, d altered bytes).
- Manifest: `manifest-momentum-001-f48ecfdb8416.json`,
  manifest_digest `f48ecfdb841667fd140c2e6bc0fd73eb0a136716218dc88efd77b8c73ca71cfb`
  (recomputes; filename is content-addressed), batch_id `momentum-001`,
  created_date 2026-12-24, supersedes legacy bundle manifest
  sha256 `21ef5bf3a009ef9281c63fdad52a712993e46b031ba0f48b84f8be4b2736d222`,
  holdout undeclared — not evaluable, sidecars for all 25 slugs.
- Counts: 25 = 20 distinct_because + 5 variant_of; executable_now 0,
  needs_operator 21, needs_precomputed_panel 4; data_status needs_evidence
  24, evidence_claimed 1 (SMA crossover); evaluable 0. Observations 83 =
  55 unavailable (needs_evidence encoded) + 22 inferred + 6 observed.
  Manifest `data_manifest_refs` populated for every candidate (47 unique
  refs total, min 1 per candidate).

## Fixes applied to the Leg B copy

1. `mechanism.structured_core` added to all 25 from
   `structured-core-vocab-v1`, assigned per actual rule (formation/holding
   buckets from pinned parameters; 3 honest `unclassified_declared`).
2. `executability_status`/`operator_requirements` moved top-level →
   `mechanism.*` (Foundry drops top-level). Also moved the other silently
   dropped identity fields: `data_tier`, `counted_variants` → `mechanism.*`;
   `distinctness_verdict`, `source_commit_semantics`, and
   `evaluation_contract.holdout_family` → manifest sidecars. No unknown
   top-level or observation-level fields remain (verified).
3. `evidence_class: needs_evidence` → `unavailable` +
   `details.status: needs_evidence`, with the manifest ref preserved inside
   `details` (hashed). Leg B's dict-shaped ref crashed
   `convention_v2.manifest_entry` (unhashable in a set); encoded as a
   string `details.data_manifest_ref` (dataset | coverage | fields |
   access) plus the structured dict as `details.data_manifest`, so nothing
   was lost and manifest refs populate.
4. `metadata.source_verified_against: abstract` on all 25 (full-text not
   claimed unverified).
5. `mechanism.falsifier_specs`: 2 per candidate derived from the existing
   falsifiers (metric + sign threshold 0); alpha/cost_model_ref null +
   blocking-for-evaluation note, not fabricated.
6. `resource_budget.max_cost_units`: non-zero planning allowance
   (100–2000 by panel size/frequency) with rationale in
   `mechanism.cost_budget_rationale`; not a measured cost.
7. Adjudication on every manifest entry from AUDIT.md +
   adjudication-2026-12-24.md + condense registry. variant_of: country →
   global-within-country-momentum, geographic + shared-analyst →
   production-complementarity-peer-momentum, intraday →
   gao-first-half-hour-last-half-hour-momentum, customer →
   customer-supplier-economic-link-predictability (conservative; see
   below). Fifty-two-week-high and overnight are distinct_because as the
   adjudication file's canonical picks. Dynamic/stop-loss/vol-managed are
   distinct_because overlay variants, same trial family.

## Integration mismatches found and resolved (no candidate swapped/dropped)

- Dict `data_manifest_ref` crashed `manifest_entry` (above). Convention
  tooling expects a string ref; Leg B produced dicts. Resolved in the
  candidate encoding, tooling untouched.
- 20 `needs_operator:<generic>` names (e.g. `cross_sectional_rank`) were
  not literally in `operator_requirements` (which named specific sorts),
  failing validator consistency. Resolved by prepending the named generic
  operator to `operator_requirements`, preserving both.
- Fifty-two-week-high still carried `adjusted_daily_equity_prices:
  observed/unchanged` beside its needs_evidence twin, contradicting the
  AUDIT claim that all its price observations were downgraded. Downgraded
  to unavailable/needs_evidence with the CRSP manifest ref (observed count
  7 → 6). No candidate dropped or swapped; all 25 Leg B slugs present.

## Open flags for the parent

- Customer adjudication goes beyond the 2026-12-24 adjudication file
  (which did not cover it): same Cohen–Frazzini principal-customer
  quintile sort exists as statarb-pairs/customer-supplier-economic-link-
  predictability. Marked variant_of conservatively; if a condense rerun
  absorbs it, the adjudicated-distinct ceiling would fall below 686.
  README quotes the instructed 686 and notes this separately.
- Alpha, cost model, and holdout remain undeclared: every record is
  not-evaluable by design. Falsifier specs warn accordingly.
- No PR opened, no #334 post, no registration performed.

## Leg F — adversarial re-check blockers F1–F5 fixed (2026-12-24)

Plain meaning: the package now says only things that are true and
implemented, a reviewer can run everything from the PR tree alone, and
retail intake actually runs under Convention v2. Still nothing
registered/evaluated/authorized; no PR opened, no #334 post. PR only
after independent sign-off.

- F1 PR-tree honesty: CONVENTION-V2 §11 now states momentum-001 v2-final
  bodies DO comply (legacy bundle/corpus do not); dangling references
  resolved by shipping tooling in-tree —
  `pr-tree/studies/ascendancy-intake/tools/convention_v2.py` +
  `test_convention_v2.py` and `vendor/foundry.py` + `vendor/PIN.json`
  (32 files total in pr-tree). Manifest sidecars scrubbed to public-safe
  volatile metadata only (lane, retrieved_at, v2_audit_date,
  mechanism_translation_original, variant_note_original where present);
  internal notes (overlap checks, internal file paths, ingested_by,
  leg-internal verdicts) remain only in local `sidecar.json`.
  `supersedes` is now structured {batch_id, manifest_digest}.
- F2 B1 mechanisms implemented in `tools/convention_v2.py` with
  regression tests: title-token Jaccard ≥ 0.40 adjudication trigger
  (in-batch both entries; vs existing on the new entry),
  `unclassified_declared` forces adjudication in preflight (all-8-
  unclassified probe rejected without adjudication), in-batch
  rfp/source_url/title collisions require adjudication on BOTH entries.
- F3 body stamp: all 25 bodies carry
  `mechanism.holdout_status=undeclared_not_evaluable` +
  `mechanism.family_id=ascendancy-intake-programme-v1` (hashed);
  validator requires them, preflight rejects a `pinned` claim under an
  undeclared manifest holdout, undeclared stamp is never evaluable.
- F4 panel parity: validator requires `needs_precomputed_panel:<name>`
  ∈ operator_requirements; fixed factor/residual/value-momentum bodies
  by prepending the panel name (REV6 already complied).
- F5 retail lanes: all 10 retail cron bodies (5 enabled + 5 queued)
  aligned to Convention v2 (structured_core/rfp-v2, mechanism
  executability enum + panel parity, pinned source_commit, volatile
  metadata to sidecar, unavailable/needs_evidence registrable not
  parked, adjudication fields, holdout/family stamps,
  convention_v2 validate gate); schedules/owners/enabled/caps/pace
  gates preserved; cron view read-back verified 10/10.
  PACE-PLAN.md quality gates aligned to match.
- Regenerated manifest: `manifest-momentum-001-a85a8d14c4f4.json`,
  digest `a85a8d14c4f46b35fb457ecc3d20a96c2b7e6ffd4929358b7b29b87fa1983e39`
  (supersedes f48ecfdb… above; regeneration is idempotent via
  `regenerate_leg_f.py`). Counts unchanged: 25 = 20 distinct_because +
  5 variant_of; executable_now 0, needs_operator 21,
  needs_precomputed_panel 4; needs_evidence 24, evidence_claimed 1;
  evaluable 0.
- Verification: validate_v2 mode=new 25/25 errors=0 (53 warnings);
  preflight_v2 strict pass checked=25 errors=0 flags=57 against both
  `candidates/` and the pr-tree copy (53 warnings + 4 adjudicated
  collision/title-similarity pair flags); test suite 32 tests OK
  locally, 32 OK (skipped=3 local-corpus parity) from the pr-tree alone.
