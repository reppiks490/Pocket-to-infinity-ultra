# Leg G — independent re-sign-off after F1–F5 fixes (2026-12-24)

Plain meaning first: the fixes are real, not receipt-deep. I re-ran the
package from an isolated copy of the pr-tree alone, re-ran the three B1
attacks that previously passed clean (all three now reject), and checked
the body stamps, panel parity, manifest digest, counts, and two retail
cron bodies myself. Nothing here proves edge, evaluability, or
registration — 0 executable_now, 0 evaluable, registrations 0.

**Verdict: SIGN-OFF for opening the PR** (not merge, not register —
neither attempted by this leg; no PR/#334 post by this leg). Merge
still requires, per the prior recheck: CI workflow per Convention §8
landing in the PR, and real-evaluator `register_candidate()` exercised
once against a throwaway store before any real registration.

Reviewer posture: I built/fixed none of this. Every check below was run
by me against `batches/momentum-001-v2-final/` + local `tools/`
(byte-identical to the pr-tree copies, verified by diff).

## F1 — pr-tree self-contained and honest: PASS

- Copied `pr-tree/` (32 files) to an isolated `/tmp` dir and ran, from
  `studies/ascendancy-intake/` alone, exactly the README commands:
  `python3 tools/convention_v2.py preflight
  momentum/manifest-momentum-001-a85a8d14c4f4.json momentum/` →
  **pass, checked=25, errors=0, flags=57**; `python3 -m unittest
  tools.test_convention_v2` → **32 tests OK (skipped=3 local-corpus
  parity)**, as README/convention state.
- pr-tree `CONVENTION-V2.md`, `tools/convention_v2.py`,
  `tools/test_convention_v2.py`, `vendor/foundry.py`, `vendor/PIN.json`
  are byte-identical to the local originals (diff clean). Candidates +
  manifest in pr-tree byte-identical to `candidates/` + manifest.
- §11 now honest: "Momentum-001's 25 bodies in the v2-final batch do
  comply with v2 … The legacy bodies they supersede … do not comply."
  The stale "do not comply" claim about this batch is gone.
- Dangling references resolved: convention/README tool/vendor paths all
  resolve inside the tree (`tools/`, `vendor/` relative to
  `ascendancy-intake/`); retro-adjudication and ledger backfill are
  stated as recorded/generated outside the PR, not pointed at as files.
- Sidecars scrubbed: manifest sidecars (25) carry only `lane`,
  `retrieved_at`, `v2_audit_date`, `mechanism_translation_original`,
  and `variant_note_original` (11). Grep of the whole pr-tree for
  `hidden_files`, `/home/`, `workspace/goals`, `cheeks102`,
  `original_file`, internal file paths, account IDs: **clean**. The
  strings `pepe_overlap_check`/`ingested_by` appear only as
  forbidden-field names in Convention §3 and the validator denylist —
  no overlap-check content, no ingested_by values are published.
  `supersedes` is now structured `{batch_id:
  momentum-001-legacy-bundle, manifest_digest: 21ef5bf3…}`.
- README claims match reality (each verified below): 20+5, 0
  executable_now / 21 needs_operator / 4 needs_precomputed_panel,
  24 needs_evidence / 1 evidence_claimed, 0 evaluable, 727=691+15+21
  with 686 ceiling, digest a85a8d14…, 57 flags, 32 tests/3 skips,
  three rfp collisions + customer/shared-analyst title flag,
  3 unclassified fields each adjudicated.
- Non-blocking nit: one candidate body (`fifty-two-week-high-proximity`
  evidence_note) mentions "Leg B"/"Leg D" internal leg names. Opaque
  to a public reviewer but honest; it is hashed identity, so fixing it
  means a superseding batch — not worth blocking PR-opening.

## F2 — B1 adjudication net: PASS (all three prior attacks now reject)

Threshold: convention §5/§10 and README state title-token Jaccard
≥ 0.40; code `TITLE_SIMILARITY_THRESHOLD = 0.40`. Match.

My own probes (built from real batch bodies, fresh manifests via
`manifest_entry`/`build_manifest`, `preflight_v2` strict):

1. **Title-similarity rename** — industry-momentum body, title +
   "revisited" (similarity 0.857), one structured-core bucket shifted
   (formation monthly_3_6 → monthly_1, so rfp differs), new source_url,
   no adjudication on the rename → **rejected** in-batch ("requires
   adjudication on both entries … none recorded on
   industry-rotation-renamed") and **rejected** vs an existing entry.
   Previously: pass, no adjudication.
2. **All-unclassified** — all 8 structured-core fields
   `unclassified_declared`, novel title/URL, no adjudication →
   **rejected** ("forces adjudication … none recorded"). 3-field
   variant also rejected. With recorded adjudication it passes —
   correct: the hatch forces review, it is not banned.
   Previously: errors=0, unique rfp minted clean.
3. **One-sided adjudication** — fifty-two-week-high/frog-in-the-pan rfp
   collision with adjudication only on the second entry → **rejected**
   naming the first; only on the first → **rejected** naming the
   second; title-similarity pair one-sided → **rejected** likewise.
   Previously: first-null/second-adjudicated passed.

## F3 — body holdout/family stamp + regenerated manifest: PASS

- All 25 bodies carry `mechanism.holdout_status:
  undeclared_not_evaluable` and `mechanism.family_id:
  ascendancy-intake-programme-v1` (checked per body).
- Pinned-claim probe: SMA body restamped `holdout_status: pinned`
  under the undeclared manifest holdout → preflight **rejected**
  ("manifest holdout is undeclared but body … 'pinned'"); it is also
  not evaluable without a pinned holdout. Deleting both stamps →
  validator errors on both. Validator requires the stamps.
- Manifest `manifest-momentum-001-a85a8d14c4f4.json`: digest
  `a85a8d14c4f46b35fb457ecc3d20a96c2b7e6ffd4929358b7b29b87fa1983e39`
  recomputes via `manifest_digest()` and matches the content-addressed
  filename. `validate_v2` mode=new: **25/25, errors=0** (53 warnings).
  `preflight_v2` strict: **pass, checked=25, errors=0, flags=57**
  against both `candidates/` and the pr-tree copy.

## F4 — panel parity: PASS

- Validator enforces `needs_precomputed_panel:<name>` ∈
  `operator_requirements` (parity with needs_operator). Negative
  probe: removing the panel name from factor-momentum's requirements
  → validator error naming the parity rule.
- The 3 previously broken bodies are fixed and verified in-body:
  factor (`characteristic_factor_return_panel_65`), residual
  (`rolling_factor_residual_panel`), value-momentum
  (`multi_market_value_momentum_panel`) — each named panel now in
  requirements; REV6 already complied. All 25 named
  operators/panels appear in their requirements.

## F5 — retail cron bodies under v2 gates: PASS (spot-check)

Cron list confirms the 5-enabled / 5-queued split. Viewed two bodies:

- `intake-retail-trend-indicators` (enabled, daily 06:37:11
  America/Chicago, cap 8 NEW/run, quota 75): v2 gates present —
  structured_core 8-field vocab + rfp-v2, title Jaccard ≥0.40 +
  unclassified adjudication (both-entries in-batch), unavailable/
  needs_evidence ledgered not parked/weed, mechanism executability
  enum with named operator/panel in requirements, holdout/family
  stamps, pinned source_commit `53fae4c8…` (pin not provenance),
  volatile metadata to sidecar/receipt only, `convention_v2.py
  validate` errors=0 gate before ledgering.
- `intake-retail-crypto-systems` (queued/disabled, daily 14:17:31,
  cap 8, quota 75): same v2 gate block present verbatim in substance;
  queued-until-enabled-1-for-1 instruction preserved.

Schedules, enabled/queued state, caps, and quotas are as listed;
PACE-PLAN.md quality gates carry the same v2 rules (structured_core,
needs-evidence registrable, mechanism executability, stamps, pinned
commit, sidecar volatile metadata, ≥0.40 adjudication).

## Regression: PASS

- Local full suite: `python3 -m unittest tools.test_convention_v2` →
  **32 tests, OK** (no skips locally; 3 corpus-parity tests run).
- Identity recompute, all 25 (not spot): `file_digest` (sha256 of
  bytes), `foundry_candidate_id` (vendored Foundry normalize), and
  `research_fingerprint` (rfp-v2) all match the manifest.
- Counts recomputed from bodies+manifest, not quoted: 25 =
  20 distinct_because + 5 variant_of; executable_now **0**,
  needs_operator 21, needs_precomputed_panel 4; needs_evidence 24,
  evidence_claimed 1; evaluable **0** (bodies and entries).

## Residuals carried forward (not PR-opening blockers)

- CI/CODEOWNERS per §8 and real-evaluator registration exercise:
  required before merge / before any registration, as before.
- Rename-away residual stands as documented in §5 (plausible
  alternative buckets mint a new rfp); the title/unclassified/
  both-entries net now actually catches the tested forms of it.
- B4 validator residuals from the prior recheck (bogus
  data_manifest_ref content, inferred/reconstructed PIT) were not in
  F1–F5 scope and remain future tightening; batch itself is honest.
- N2 URL hygiene (2 plain-http, SSRN tracking params) unchanged,
  non-blocking.

Sign-off scope: opening the PR with exactly this pr-tree (32 files).
Any change to candidate bodies, manifest, convention, or tooling
after this sign-off voids it for the changed bytes — re-run preflight
+ tests and re-sign if the digest moves off a85a8d14….
