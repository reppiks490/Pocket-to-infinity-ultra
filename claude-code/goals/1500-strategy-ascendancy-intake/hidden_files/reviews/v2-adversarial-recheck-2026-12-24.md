# Leg E — adversarial re-check of Convention v2 + momentum-001-v2-final (2026-12-24)

Plain meaning first: the batch itself is honest — identities recompute, 0
executable_now, 0 evaluable, 24/25 needs-evidence, B7 fixes real. But the
package as it would open in a public PR still contains a convention document
that (a) says this batch's bodies do not comply with v2, (b) claims two
dedupe mechanisms the code does not implement, and (c) points reviewers at
tooling paths that are not in the PR. Those are cheap to fix now and
embarrassing to fix after review starts. Separately, the retail lane cron
bodies still run pre-v2 gates, so new intake is not actually being produced
under Convention v2 yet.

**Verdict: NEEDS-CHANGES before opening the PR** (not merging, not
registering — neither was attempted). Blocking fixes F1–F4 below; F5 blocks
claiming v2-gated intake, not the PR. Everything else passes. Registrations
remain 0, pilot-001 0/5. No PR/#334/registration performed by this leg.

Reviewer posture: I did not build v2. All checks below were re-run or
attacked with my own probes, not taken from receipts.

## 1. Independent recomputation (all pass)

- `python3 -m unittest tools.test_convention_v2`: **26 tests, OK** (re-run).
- `validate_v2` mode=new: 25/25, errors=0 (re-run per candidate).
- `preflight_v2` strict against `candidates/` **and** pr-tree copy:
  pass, checked=25, errors=0, flags=56 both (re-run).
- Manifest digest recomputes; filename `manifest-momentum-001-f48ecfdb8416.json`
  is the content-addressed name. Header pins present (schema/convention/
  body/vocab versions, foundry_source_commit + blob, ingested_against_commit,
  family_id, holdout undeclared, supersedes, counts, registration_status
  not_registered, authority flags false).
- Every entry's `file_digest` (sha256 of bytes), `foundry_candidate_id`
  (vendored Foundry `normalize_candidate`), and `research_fingerprint`
  (rfp-v2) recomputed by me: 25/25 match. Unique: 25 digests, 25 candidate
  IDs, 22 rfp-v2 (3 collisions, all adjudicated on both sides in this batch).
- pr-tree candidates + manifest **byte-identical** to `candidates/` +
  manifest (diff/cmp clean). Vendored `foundry.py` sha256 matches PIN.json.
- Counts verified, not quoted: 20 distinct_because + 5 variant_of;
  executable_now **0**, needs_operator 21, needs_precomputed_panel 4;
  needs_evidence 24, evidence_claimed 1 (SMA crossover); evaluable 0;
  observations 83 = 55 unavailable + 22 inferred + 6 observed.
- The 6 `observed` claims are all genuinely public data with a
  data_manifest_ref in hashed details (ETF prices, Fed H.10/BIS FX, FRED
  T-bill ×2, Ken French factors, FRED SP500). No unsupported observed claim
  found in the 25. The 22 `inferred` are all cost/borrow model assumptions
  labelled as such. B4 audit of this batch is real.
- Tamper probe: editing one adjudication in a manifest copy → preflight
  rejected (digest mismatch). Descriptor-key cosmetic edit → contract
  identity hash unchanged, Foundry contract_hash/candidate_id change
  (exactly as §7 claims).

## 2. Legion Changes 1–5

1. **Three identity fields, frozen spellings — PASS.** Manifest declares all
   three per candidate; loader recomputes all three (plus contract hashes,
   executability, data_status) and rejects on mismatch. No legacy spellings
   in the batch.
2. **Metadata-is-identity trap — PASS.** No volatile keys in any of the 25
   bodies (checked); volatile data lives in manifest sidecars; §3 rules
   stated. Residual: sidecars are inside the public manifest (see §4).
3. **Derivation pins in manifest header — PASS.** All pins are fields.
   Minor: `supersedes` is a free-text string containing an internal path +
   sha, not the batch_id/manifest_digest §8 specifies.
4. **Preflight via Foundry's own normalize — PASS.** Vendored byte-exact
   copy, imported by preflight; float-budget and other Foundry rejections
   therefore apply.
5. **Dot cases sharpened + store order — PASS with note.** Cases (a)–(d)
   are runnable tests and pass, incl. whitespace-reformat-is-not-replay.
   Store order (Foundry → journal → evaluator), foundry_only resume,
   evaluator_only hard error: implemented and tested — but against fake
   stores; the real evaluator `register_candidate()` is not vendored and
   has never been exercised by this loader. Acceptable for PR-opening;
   must be exercised before any real registration.

## 3. Pepe B1–B7

- **B1 dedupe — PARTIAL / FAIL as specified.** Structured core + retro
  adjudication are real, and the batch's collisions are adjudicated. But
  three attacks succeed against the mechanism §5 describes:
  (i) **Title-similarity trigger does not exist in code.** §5 promises
  adjudication on "title-token similarity above the condense threshold";
  `preflight_v2` checks only rfp + source_url. My probe: near-identical
  title, one bucket shifted, new URL → preflight **pass**, no adjudication.
  (ii) **`unclassified_declared` does not force adjudication.** §5/§1 say
  it "forces adjudication review"; code only warns. Probe: 3 fields (and
  even all 8 fields) unclassified → errors=0, and it mints a unique rfp,
  i.e. the escape hatch is also a dedupe escape.
  (iii) **In-batch collision requires adjudication only on the second
  entry.** Probe: two colliding candidates, first adjudication=null,
  second distinct_because → preflight **pass**. (This batch happens to
  adjudicate both sides; the mechanism doesn't require it.)
  Plus the inherent residual: plausible alternative bucket assignments
  (formation monthly_12→monthly_3_6, weighting equal→rank_weighted) rename
  the same rule to a new rfp with errors=0. Controlled vocabulary shrinks
  the rename space; it does not close it. That residual is acceptable only
  if (i)–(iii) are fixed so the adjudication net actually catches it.
- **B2 provenance/canonical body — PASS.** candidate-body-v1 field list is
  explicit and matches vendored Foundry; source_commit is pinned and
  labelled not-provenance in convention, README, and sidecars; manifest
  carries candidate IDs. Minor tension: all 25 claim
  `source_verified_against: abstract` while `source_quality.
  public_description_sufficient: true` — defensible, but a reviewer will ask.
- **B3 holdout/family — PARTIAL.** Family_id on header+entries, contract
  identity excludes descriptor_keys (verified by probe), holdout stamp in
  manifest header + `evaluable: false` on every entry. **But there is no
  not-evaluable/family stamp inside the candidate bodies** — mechanism has
  executability/data_tier, evaluation_contract still just says
  `protected_holdout_required: true`. If registered, the Foundry record
  itself carries no holdout-undeclared stamp; only manifest + journal do.
  Residual: renaming an objective (`net_sharpe_ratio` → `..._v2`) mints a
  new contract identity — descriptor-proof, not objective-name-proof.
- **B4 unavailable honesty — PASS for the batch, PARTIAL for the validator.**
  55 unavailable, downgrades real (see §1). But future laundering still
  passes: observed licensed data with a bogus ref string ("trust me") →
  errors=0, evidence_claimed; PIT consensus as `inferred` → errors=0,
  evidence_claimed, and Foundry marks it `usable_for_confirmation: true`;
  CRSP as `reconstructed` likewise. Keyword check looks at observation
  name only, ref content is never validated, inferred/reconstructed are
  never gated.
- **B5 executability — PASS for the batch.** 0 executable_now verified;
  statuses in mechanism (hashed); no silent approximation claimed.
  Residuals: a false executable_now claim passes validation trivially
  (argmax rule + weighted_sum → errors=0; §11 admits this, evaluator
  capability manifest still owed). And 3 panel candidates name a panel in
  the status that is not in operator_requirements (factor, residual,
  value-momentum) — validator requires exact-name consistency for
  needs_operator but only non-empty for needs_precomputed_panel.
- **B6 manifest/loader — PARTIAL.** Loader + dot cases + idempotency +
  partial resume are real runnable code with tests. Content-addressed
  filename satisfies Pepe's "CI **or** content-addressed" alternative.
  CI/CODEOWNERS enforcement is specified (§8), **not landed** — not
  blocking for *opening* the PR if the workflow lands in the same PR
  before merge; blocking for merge. Ledger backfill is proposed, not
  merged (stated honestly). Concurrent-loader lock still owed (named §11).
- **B7 momentum-001 fixes — PASS.** REV6 pinned holding_months=6, 12m +
  SUE/ABR as counted variants in mechanism; dual-momentum citation now
  matches the bond-switch rule (author GEM page + paper/book both cited,
  paper module a counted variant); crypto is long-only with liquidity
  floors, original long-short a counted not-evaluable variant; customer +
  factor downgraded to needs-evidence with named manifests (factor list
  honestly unspecified_not_reproducible_yet). All source_commits unified
  to the pin. REV6 source is now a DOI, not academia.edu.

## 4. PR-readiness of pr-tree

Good: README counts are honest (raw 727 = 691 canonical + 15 variants +
21 weeded, 686 ceiling, 0 evaluable, 0 registered, overlays disclosed,
customer-variant caveat disclosed). No secrets found; hypothesis/entry
text short own-words (max ~463 chars). No copied code/text apparent.

Blocking / misleading:
- **CONVENTION-V2.md §11 is stale and false for this PR**: "Momentum-001's
  25 legacy bodies do not comply with v2 (no structured_core…)" — the PR
  ships the regenerated bodies that do. A reviewer reading the convention
  first will conclude the batch is non-compliant.
- **Dangling references**: convention + README point at `tools/…`,
  `hidden_files/vendor/foundry.py`, `condense/adjudication-2026-12-24.md`,
  `hidden_files/ledger-v2-backfill-proposed.jsonl` — none in the pr-tree.
  Reviewer cannot run preflight or the 26 tests from the PR. Either ship
  the tooling in the tree or rewrite references to say where it lives and
  that it is not part of this PR.
- Convention §5 claims title-similarity + unclassified-forces-adjudication
  mechanisms that don't exist (B1 above) — false mechanism claims in the
  PR's own spec document.
- Manifest sidecars publish internal process notes: `pepe_overlap_check`
  texts, `leg_b_candidate_file`/`original_file` internal paths,
  `ingested_by`. Not secrets, but internal leakage a public reviewer
  doesn't need; scrub or justify.
- N2 hygiene residual: 2 plain-http URLs (one the technicalanalysis.org.uk
  BLL rehost Pepe flagged), SSRN abstract links with tracking params
  (`rec=1&srcabs=…`), conference-PDF and author-page links. Better than
  before (REV6 DOI), not clean.

## 5. Pace gates vs Convention v2 (cron spot-check)

`intake-retail-trend-indicators` (enabled, daily) body checked via cron
view. It does **not** match Convention v2:
- Fingerprint gate is the old free-text fields (family/entry_rule_type/…),
  no structured_core / rfp-v2.
- Unavailable handling still says park on weed list "if intake_tools
  blocks" — but intake_tools.py has been fixed (unavailable is valid,
  B4 comment in code). The park instruction is now pure inconsistency:
  honest candidates get weeded instead of ledgered needs-evidence.
- Executability required in **metadata** with a different enum
  (needs_data / non_operationalizable…) vs mechanism.* +
  needs_operator:<name> in v2. Metadata placement also reintroduces the
  identity trap.
- source_commit = "current Icarus HEAD" vs pinned commit; retrieved_at /
  ingested_by instructed into body metadata (volatile, hashed).
PACE-PLAN.md gates 1–3 have the same divergences. So Stage-1 pace is
running, but not under v2 gates; new retail intake will need the same
regeneration momentum-001 just went through. Not PR-blocking; blocking
for any claim that intake now follows Convention v2.

## 6. Exact blocking fixes

Before opening the PR:
- **F1.** Fix pr-tree CONVENTION-V2.md: remove/replace the stale §11
  momentum bullet; resolve dangling tooling/condense/hidden_files
  references (ship tooling in-tree or state plainly it lives outside the
  PR); same for README Verification section. Scrub manifest sidecars of
  internal paths/overlap-check notes or explicitly justify publishing
  them (scrubbing changes manifest digest → regenerate + rename).
- **F2.** Make B1 mechanism match §5, with tests: title-token similarity
  trigger in preflight; any `unclassified_declared` requires adjudication
  on that entry; in-batch rfp/URL collisions require adjudication on
  **both** entries. (Alternative: amend §5 to drop the claims — weaker,
  not recommended; the rename-away residual needs the net.)
- **F3.** Stamp not-evaluable + family inside the body mechanism
  (e.g. `mechanism.holdout_status: "undeclared — not evaluable"`,
  `mechanism.family_id`) so a registered Foundry record cannot be
  mistaken for holdout-protected; regenerate identities/manifest.
  (Alternative: convention amendment explicitly accepting manifest-only
  stamp with reasoning — must be a decision, not an oversight.)
- **F4.** Panel-name consistency: validator requires
  needs_precomputed_panel:<name> ∈ operator_requirements (parity with
  needs_operator); fix the 3 bodies in the same regeneration as F3.

Before merge (not opening): CI workflow per §8 in the PR; real-evaluator
register_candidate exercised once against a throwaway store.
Before claiming v2 intake (F5): align PACE-PLAN gates + all lane cron
bodies to Convention v2 (structured_core, unavailable ledgered not
parked, mechanism executability enum, pinned source_commit, volatile
metadata to sidecars).

Non-blocking, same pass where cheap: https/canonical source URLs + strip
SSRN tracking params (N2); structured `supersedes`; validator tightening
for inferred/reconstructed PIT + data_manifest_ref shape; objective-name
vocabulary for contract identity.

With F1–F4 done and preflight/tests re-run green, this converts to
SIGN-OFF for opening the PR without further adversarial review. Merge and
registration remain separate gates.
