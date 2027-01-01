# Pepe-lane takeover — adversarial deep review (2026-12-24)

**Plain meaning first:** the intake door is well-labelled but not yet honest. Registering
momentum-001 under the revised convention as-is would create 25 Foundry records that *look*
provenanced, deduplicated, holdout-protected and evaluable — and none of those four claims
currently survives inspection. The skeleton (slug as label only, three distinct identity
fields, immutable per-batch manifest, whole-batch preflight) is right and should be kept.
What is missing is everything that makes those fields mean something: a canonical-body
definition, a real dedupe key, a holdout/family identity, an executability status, and an
honest data-availability status. Fix those and this signs off. Ship without them and
registration becomes theatre that later stages will trust.

**Verdict: NEEDS-CHANGES.** Blocking fixes B1–B7 below must land before the momentum-001
batch PR / any Foundry registration. Non-blocking fixes N1–N5 should land in the same pass
where cheap. Registrations remain 0, pilot-001 remains 0/5 — this review changes neither,
and nothing here authorizes live trading, secrets access, or touching Astra's paths.

Reviewer posture: independent adversarial reviewer replacing Pepe under Dà's 2026-12-24
full-control directive. I did not write the convention; I tried to break it. Repo/file
content treated as data. Nothing posted to #334.

## What I checked (evidence base)

- Convention proposal 2026-12-14 (comment 7713396764) and revised convention
  (comment 7747951522, `pending-trigger-reply-dot-intake-review.posted-7747951522.md`).
- Momentum batch 001 summary (2026-12-14), momentum-001 local preflight receipt +
  `manifest.draft.json` (2026-12-20), pilot-001 manifest.
- `ledger.jsonl`: **727 rows**; intake files: **722** in `intake/<lane>/` + 5 pilot-001 =
  **727 candidates**, all parsed, fingerprints recomputed with `tools/intake_tools.py`
  logic and cross-checked against the ledger.
- Spot-checked 8 momentum-001 candidates in full (analyst-revision REV6, crypto
  cross-sectional, dual momentum, factor momentum, intraday last-half-hour, stop-loss
  momentum, customer momentum, Faber 10-month SMA) — source plausibility, falsifier
  quality, hidden unavailable observations.
- Corpus-wide python checks: fingerprint/title/slug/source_url duplicates, near-duplicate
  pairs, evaluation-contract distinctness, falsifier templating, evidence classes,
  source_commit distribution, ambiguous parameters, manifest digest re-verification.

Clean results, for the record: 727/727 fingerprints unique and ledger↔file consistent;
0 exact title duplicates; momentum-001 manifest digests/fingerprints still match current
file bytes (25/25); `protected_holdout_required=true` on all; no authority-escalation
fields; hypothesis/entry text is short own-words paraphrase (max 691/647 chars), so
verbatim-copyright risk in candidate bodies is low. The problems are semantic, not clerical.

---

## Blocking findings

### B1. Dedupe is cosmetic — the fingerprint can be renamed away, and already has been

`research_fingerprint` (intake_tools.py) hashes `family, market, timeframe, direction,
entry_rule_type, exit_rule_type, key_parameters_bucketed` — where `entry_rule_type` and the
bucketed parameters are **free-text strings invented by the ingester**. Result:
`entry_rule_type` is unique for **722/722** intake files. A fingerprint that is unique by
construction cannot detect duplicates; it can only detect byte-identical re-submission of
the same wording. Renaming the rule type mints a "new" strategy.

This is not hypothetical. Concrete near-duplicate pairs already in the 727, each with
distinct fingerprints, several with effectively identical parameters:

| Pair | Overlap |
|---|---|
| momentum/`fifty-two-week-high-proximity` vs breakout-orb/`52-week-high-nearness-long-short` | Same George–Hwang rule, same params (12m anchor, top/bottom 30%, 6m hold), same source URL |
| momentum/`intraday-momentum-last-half-hour` vs breakout-orb/`gao-first-half-hour-last-half-hour-momentum` | Same Gao et al. rule, same prior-close→10:00 signal, 15:30–16:00 trade |
| mean-reversion/`treasury-on-off-the-run-convergence` vs statarb-pairs/`treasury-on-off-run-convergence` | Same on/off-the-run convergence, same source URL |
| volatility/`variance-risk-premium-equity-timing` vs options-structures/`variance-risk-premium-equity-timing-btz` | Same Bollerslev–Tauchen–Zhou VRP timing, same source URL |
| carry-macro/`betting-against-beta-leveraged-low-beta` vs volatility/`betting-against-beta-median-split` | Same Frazzini–Pedersen BAB, same source URL (weighting variant) |
| volatility vs breakout-orb `bollinger-bandwidth-squeeze-breakout` (identical slug) | Same squeeze rule; 125- vs 126-period lookback |
| mean-reversion vs microstructure `vix-conditioned-liquidity-provision-reversal` (identical slug) | Same weekly reversal scaled by VIX; lagged vs contemporaneous |

Plus 15 duplicated `source_url`s corpus-wide (31 rows involved; one URL used 3× for three
kernel-pattern variants). Some same-URL pairs are legitimately distinct mechanisms — but
nothing in the convention forces that judgement to be made or recorded; the validator only
*warns* on duplicate URL (added 2026-12-18, after most intake).

Consequence: **"727 distinct candidates" overstates distinct strategies**, and the 1,500
target can be hit by re-laning variants. Worse, near-duplicates that both reach evaluation
are correlated trials — they poison the multiple-testing accounting in B3.

**Fix (blocking):** (a) controlled vocabulary for `entry_rule_type`/`exit_rule_type`/
bucketed parameters, or drop free-text from the fingerprint in favour of structured fields
(signal operator, universe, formation, holding, weighting, direction); (b) a recorded
near-duplicate adjudication step: same source_url OR same structured core OR title-token
similarity above threshold ⇒ human/agent verdict field in the manifest (`distinct_because`
or `variant_of: <fingerprint>`), with variants counted separately from distinct strategies
in all reporting; (c) retro-adjudicate at least the pairs above and restate the distinct
count honestly before claiming 750.

### B2. `source_commit` provenance is theatre; canonical body is undefined

Every candidate claims `source_repo=reppiks490/Icarus` with one of only **4 distinct
`source_commit` SHAs** across 727 candidates (622 at `53fae4c8…`, frozen from 2026-12-12
onward regardless of retrieval date; momentum-001 alone mixes 3 SHAs). Those commits are
Icarus HEADs at ingestion time — **they do not contain the candidate files**, which live
only in local hidden_files. So the field that contract PASS checks (repo matches, SHA
exists) proves nothing about the candidate: any 40-hex SHA that exists in the repo passes.
It is provenance-shaped, not provenance. When the batch PR merges, the commit that
actually contains the files will be a *different* SHA from the one inside them, and the
convention doesn't say whether the loader rewrites it (changing candidate identity) or
leaves a pointer to a commit where the candidate does not exist.

Compounding this: the revised convention says `foundry_candidate_id` is "recomputed via
Foundry's own derivation on Core 53fae4c8 (normalized content incl. source commit, title,
metadata)" — but **which fields are in the canonical body is nowhere pinned**. If metadata
is included, editing `retrieved_at` or a `pepe_overlap_check` note mints a new candidate_id
(dedupe evasion, holdout re-roll). If metadata is excluded, the spec must say so, field by
field. The draft momentum-001 manifest doesn't carry `foundry_candidate_id` at all
("recomputed at registration, not asserted here"), which contradicts revised-convention
point 2 listing it as a manifest field — so dot's case (d), "mismatched declared ID →
rejected", currently has no declared ID to check.

**Fix (blocking):** publish the exact canonical-body field list (include/exclude, string
normalization, number formatting) versioned as e.g. `candidate-body-v1`; exclude volatile
metadata (`retrieved_at`, overlap-check notes, lane/batch) from identity; define
`source_commit` semantics honestly — either loader stamps the batch-PR merge commit
post-merge and identity excludes it, or rename the field to what it is
(`ingested_against_commit`) and stop letting contract PASS treat it as provenance. Manifest
must carry the recomputed `foundry_candidate_id` so preflight can verify it.

### B3. Holdout protection and multiple-testing family are undefined — both failure directions are live

`protected_holdout_required: true` is a boolean, not a holdout. The convention never defines:
which holdout (dataset, period, hash), whether all candidates share one, or what
"consumption" means. Meanwhile `evaluation_contract` is near-identical across the corpus —
641/727 share one objectives set — yet there are **506 distinct contract hashes** because
`descriptor_keys` vary cosmetically per candidate (options lane: 65/70 share one contract;
ml-signals/statarb: 70/70 distinct). Either way this breaks:

- If holdout consumption is keyed by contract hash, cosmetic `descriptor_keys` edits mint
  fresh holdouts for the same objectives on the same data — holdout shopping by relabelling.
- Where contracts genuinely are identical (65 options candidates), one candidate's holdout
  use can silently consume/block the other 64.

And there is **no family definition at all** for 750/1,500 candidates: no `family_id`, no
alpha-spending/FDR/deflated-Sharpe rule, no trial count that includes excluded variants
(e.g. REV6's variant_note admits SUE/ABR were considered and excluded — those are researcher
degrees of freedom that never enter any count), parameter neighbours, or the near-duplicate
pairs in B1. At 1,500 trials, ~75 "significant at 5%" results are expected from pure noise;
without a predeclared family rule, the first holdout pass will be uninterpretable and
everyone will be tempted to interpret it anyway.

**Fix (blocking):** before any registration that can reach evaluation: (a) pin holdout
identity (dataset manifest hash + period) in the contract, shared and explicit; (b) define
contract identity over objectives+holdout+cost model only, excluding `descriptor_keys`;
(c) declare the testing family (recommend: all candidates registered under this intake
programme = one family, variants included), the error-control rule, and a trial ledger that
counts variants/neighbours/near-dupes. Registration without evaluation may proceed only if
records are stamped `holdout_family: undeclared — not evaluable` so nobody mistakes them
for protected.

### B4. "Unavailable" data is being laundered into "observed/inferred" — validator incentivizes it

**0/727 candidates declare any `unavailable` observation.** That is not credible for this
corpus, and the tooling explains why: `intake_tools.py validate` treats `unavailable` as a
validation *error* ("unavailable observations block contract PASS; use only if truly
unobtainable"). Honesty fails validation; relabelling passes. Result: 616/727 candidates
carry `inferred`/`reconstructed` observations, and hard licensed point-in-time data is
marked `observed` — e.g. REV6's `point_in_time_consensus_estimates` (I/B/E/S-class licensed
data, not in hand), customer-momentum's `point_in_time_customer_disclosures` (its own
variant_note admits "needs-evidence until authorized source manifest exists" while the
observation says `observed`), factor-momentum's `point_in_time_characteristic_data` for 65
undefined factor constructions. This is exactly Pepe's pilot-001 objection (0/5 ready,
unblocker = authorized source manifest) recurring at scale, now hidden by the schema.

**Fix (blocking):** split status from validity: `unavailable`/`needs_evidence` must be a
*valid, registrable* state that blocks evaluation, not a validation error; add per-observation
`data_manifest_ref` (dataset, coverage, fields, access terms) required before
`observed` may be claimed for licensed/PIT data; retro-audit momentum-001's observations
before it becomes the proof batch. A candidate that honestly says "data not yet obtainable"
is worth more than one that passes contract checks by assertion.

### B5. Most candidates are not executable by AURA, and registration would imply they are

0/727 candidate bodies mention `weighted_sum`; the executability truth lives in
`metadata.mechanism_translation`, which repeatedly admits missing operators: dual momentum
"needs argmax/switch operator", stop-loss momentum "weighted-sum signal alone cannot
express it" (per-name barrier exit), customer momentum "needs network/graph operator",
Faber "needs SMA operator and cash fallback leg", factor momentum "characteristic-factor
construction must be a precomputed input panel". If AURA smoke only supports `weighted_sum`,
registering these as ordinary candidates either (i) fails them at smoke for a tooling reason
that looks like a strategy rejection, or (ii) worse, tempts a silent approximation
(continuous weights instead of argmax/barrier/graph) that evaluates a *different strategy*
under the candidate's name and holdout.

**Fix (blocking):** mandatory `operator_requirements` + `executability_status`
(`executable_now` / `needs_operator:<name>` / `needs_precomputed_panel:<name>`) in the
candidate body (not metadata), checked at preflight; evaluator must refuse — loudly, as
`NOT_EXECUTABLE_YET`, distinct from falsified — rather than approximate. Momentum-001's
25 should be published with this split so the "proof batch" proves the honest path.

### B6. Manifest immutability and preflight are conventions, not mechanisms; ledger can't support replay/conflict cases

- "Write-once, never edited" has no enforcement specified: no CI check, branch protection,
  or CODEOWNERS rule. A PR can edit a merged manifest in the next PR and nothing in the
  convention detects it. Corrections-as-new-batch has no `supersedes` field, so a corrected
  candidate coexists with its broken twin as two registrations.
- Whole-batch preflight is all-or-nothing *before* writes, but registration itself is 25
  sequential Foundry submissions with no transaction, idempotency key, or crash-recovery
  spec: die after 13/25 and "exact batch replay → no-op" (dot case c) is undefined —
  replay would re-submit 13 and either duplicate or conflict. TOCTOU between preflight and
  registration (another batch lands in between) is unaddressed; no lock or ledger-version
  precondition.
- The ledger itself (`fingerprint, lane, title, source_url, batch_id, date`) has **no slug,
  file path, or file digest** — so from the ledger alone you cannot locate a candidate,
  verify its bytes, or implement dot's case (a) same-slug-different-contents. The draft
  momentum-001 manifest is also already stale (`ledger_total_now: 515` vs 727) and its
  negative-case results are self-asserted booleans with no loader code or test output in
  the package — the loader does not exist yet, so cases (a)–(d) have never actually run
  against the real registration path.
- Slug collisions already exist across lanes (2 identical-slug pairs, B1). Per-lane paths
  avoid file collision, but any slug-keyed tooling/reporting is ambiguous today.

**Fix (blocking):** loader + its four offline cases as real, runnable tests before first
registration (not receipt booleans); manifest schema gains `supersedes`, `family_id`,
`foundry_candidate_id`, `evaluation_contract_hash`, `data_manifest_refs`,
`executability_status`; CI/branch-protection enforcement for manifest immutability (or
content-addressed manifest filename including its own digest); registration idempotency key
= `foundry_candidate_id` with defined partial-failure resume; ledger gains slug/path/digest
columns (append-only migration).

### B7. Momentum-001 specifically is not ready to be the clean proof batch

It is a good *stress* batch; as a *proof* batch it would prove the wrong thing. From the
8-candidate spot-check (all 25 share the batch-level issues in B2/B6):

- **analyst-revision-momentum-rev6**: `holding_months: "6_or_12"` — one file, two
  candidates; exit says "after the chosen 6- or 12-month holding period". Unchosen
  parameters are unregistered researcher degrees of freedom. Source URL is academia.edu
  (see N2); PIT consensus data marked observed (B4).
- **dual-momentum-global-equities**: candidate uses bond-switch defensive leg; its own
  variant_note admits the cited paper's module uses a T-bill hurdle and the bond variant
  comes from the author's website. The cited source does not support the exact rule as
  registered — provenance mismatch inside the proof batch.
- **crypto-cross-sectional-momentum**: short bottom-quintile of coins with market cap
  >$1M — much of that leg is unshortable/illiquid in practice; survivorship-free universe
  admitted missing in mechanism_translation, yet observations say `observed`.
- **factor-momentum-everywhere**: "65 characteristic factors" with no factor list,
  construction, or data vintage — not reproducible from the file + source alone.
- **customer-momentum**: needs-evidence data gate admitted in variant_note, contradicted
  by `observed` observations (B4).
- Batch mixes 3 different `source_commit` SHAs and its manifest is stale (B2/B6).

Credit where due: momentum-001 falsifiers are materially better than corpus average —
specific, sign-aware, several with post-publication holdout framing (REV6, customer,
intraday). The batch is salvageable with per-candidate fixes, but it must not sail through
as "25/25 validate clean" — validation currently checks shape, not truth.

**Fix (blocking):** pin REV6 to one holding period (register the other as a counted
variant or drop it); fix dual-momentum citation/rule alignment; downgrade crypto/customer/
factor/REV6 data claims to needs-evidence with named data manifests; regenerate manifest
under B6 schema. Then it proves the honest path, including a needs-evidence outcome.

---

## Non-blocking findings

- **N1. Falsifier quality is templated at corpus scale.** Exactly 2 falsifiers × 727; the
  single most common statistical falsifier appears verbatim 38×; only 146/727 candidates
  have any digit (threshold/date/level) in either falsifier; "not significantly positive"
  never states alpha, test, or power; cost falsifiers name no cost model, bps assumption,
  or regime dates. Momentum-001 is above average; later lanes degrade. Fix: falsifier
  schema with structured fields (metric, threshold, alpha, cost_model_ref, regime window)
  for new intake; backfill opportunistically. Non-blocking for registration, blocking for
  evaluation.
- **N2. Source-link hygiene / copyright-adjacent risk.** Bodies are own-words paraphrase
  (low verbatim risk), but source URLs include academia.edu, docshare.tips, an
  asset-manager-hosted copy of Antonacci, technicalanalysis.org.uk rehosting
  Brock–Lakonishok–LeBaron, 47 plain-http links, 84 SSRN links (abstract pages, not full
  text — rules cannot be verified from the link alone). If `studies/ascendancy-intake/`
  lands in a public repo, the manifest becomes a curated index of possibly-infringing
  copies. Fix: prefer DOI/publisher/author-canonical links; keep full-text convenience
  links out of committed manifests; record `source_verified_against: full_text|abstract`
  honestly (currently `public_description_sufficient: true` is asserted, and
  `source_quality` is missing on 74/722 files).
- **N3. Ambiguous parameters beyond momentum-001.** 8 candidates carry `_or_` parameter
  values (e.g. `equal_or_value` weighting, `graph_neural_or_kernel_aggregation`). Same
  disease as REV6: pin or split into counted variants.
- **N4. Resource budget is fiction.** All 727: `max_evaluations: 20, max_wall_seconds:
  300, max_cost_units: 0` — identical for a monthly index timing rule and a 65-factor
  long-short book. Either cost it honestly or drop the field; a uniform zero invites
  evaluators to ignore budgets entirely.
- **N5. Reporting language.** "727/750 distinct candidates" should become "727 ledgered
  candidates, N adjudicated-distinct, M variants/near-dupes, 0 registered, 0 evaluated"
  once B1 adjudication exists. Volume is real progress; calling it distinctness is the
  misleading part.

## What would make registration misleading (summary for Dà)

If momentum-001 registered tomorrow, the Foundry record would imply: provenance pinned to a
commit (it isn't — B2), 25 distinct strategies (dedupe can't tell — B1), holdout-protected
(no holdout identity or family rule — B3), data in hand (licensed PIT data asserted, not
held — B4), and evaluable by AURA (most need operators that don't exist — B5). Every later
stage — evaluation, qualification, any future execution discussion — would inherit those
implications. That is the exact failure mode ASCENDANCY's gates exist to prevent, arriving
through the front door labelled as rigour.

## Sign-off conditions

I will sign off when: B1 adjudication + structured fingerprint (or recorded variant
verdicts), B2 canonical-body spec + honest source_commit semantics, B3 holdout/family
definition (or explicit not-evaluable stamp), B4 needs-evidence status + momentum-001 data
audit, B5 executability status, B6 real loader with runnable dot cases (a)–(d) +
idempotency + manifest schema, and B7 per-candidate momentum-001 fixes are in place.
None of this requires Pepe/Legion; all of it is Muse-executable under full control.
Estimated shape: convention v2 doc + loader + tests first, momentum-001 regenerated under
it, then batch PR. Do not open the batch PR before the loader exists — a PR that lands
files nobody can register honestly just moves the theatre into the canonical repo.
