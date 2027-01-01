# Legion-lane takeover — Foundry field review (2026-12-24)

Plain meaning: the revised intake convention points the right way, but it is not
safe to open the momentum-001 batch PR yet — the manifest draft is missing the
Foundry candidate_id field entirely, and three identity traps in the real
Foundry code are not written down in the convention. Fix the five exact items
below (spec/manifest edits, no Foundry code change) and this lane signs off.
Pilot-001 stays 0/5 ready; Foundry registrations stay 0. Nothing was posted to
issue #334; no registration was performed.

**Verdict: NEEDS-CHANGES** (exact changes in §4; re-check is mechanical).

## 1. What was read

- Revised convention: #334 comment 7747951522 (local copy
  `pending-trigger-reply-dot-intake-review.posted-7747951522.md`), superseding
  the 2026-12-14 proposal (comment 7713396764).
- `reppiks490/Icarus` `icarus_engine/ascendancy/foundry.py` (623 lines, blob
  SHA 5db685ab…) and `evaluator.py` (713 lines), read read-only via the GitHub
  connector as reppiks490. Line numbers below are that read.
- Local: `tools/intake_tools.py`, `ledger.jsonl` (727 rows),
  momentum batch summaries, and the 2026-12-20 momentum-001 preflight draft
  manifest + receipt.

## 2. How Foundry identity actually works (evidence)

`normalize_candidate()` (foundry.py:203-289) builds a semantic dict and sets
`candidate_id = sha256(canonical_json(semantic_without_candidate_id))`, where
canonical JSON is `json.dumps(sort_keys=True, separators=(",",":"),
allow_nan=False)` UTF-8 (foundry.py:86-92). The semantic dict includes:
`schema_version="icarus-ascendancy-candidate-v1"` (line 25, 268), origin
(lowercased/stripped), source_repo, source_commit (lowercased, exact 40-hex),
title, hypothesis (stripped), mechanism and expected_advantage **verbatim**,
required_observations normalized+sorted (adds `usable_for_confirmation`,
lowercases evidence_class), falsifiers sorted/deduped/stripped,
parent_candidate_ids/parent_genome_ids sorted/deduped, evaluation_contract
normalized (objectives sorted, descriptor_keys sorted/deduped, plus its own
`contract_hash`), resource_budget (max_cost_units coerced to float),
**metadata verbatim** (lines 261-264, 282), stage="PROPOSED", and the three
authority flags forced False. Authority escalation in the body is rejected
(lines 206-211); protected holdout must be required (line 149-150).
`register()` (lines 385-462) is per-candidate and idempotent: replaying the
identical semantic returns `idempotent: True`; same id with different bytes
raises an integrity error. `evaluator.py:401-461` `register_candidate()` is a
**separate store** using the same `normalize_candidate()` and the same
idempotent-replay rule. Unknown top-level body fields (slug, supplied
fingerprint, supplied candidate_id) are silently dropped — never hashed.

## 3. Local recomputation test (replication, not imported repo code)

Replicated the canonicalization above in stdlib Python and ran it on the real
momentum-001 package: **25/25 candidates normalize clean, 25 unique
candidate_ids, and all 25 manifest file_sha256 values match the exact file
bytes.** Example (`time-series-momentum-futures`): three identities are
genuinely distinct — file_digest `a813dffb…`, research fingerprint
`695e78fa…`, foundry candidate_id `f0daf510…`.
Sensitivity checks **10/10 as expected**, including the traps: adding
slug/fingerprint/candidate_id top-level does **not** change candidate_id;
changing `metadata.lane`, `metadata.retrieved_at`, adding `batch_id` inside
metadata, or changing source_commit **does** change it; title whitespace,
falsifier order, and observation order do not; `max_cost_units` 0 vs 0.0 does
not (float coercion); mechanism parameter 12 vs 12.0 **does** (verbatim
mechanism hashing).

## 4. Check against dot's five requirements + exact changes needed

1. **Three distinct identity fields — PARTIAL.** Convention names them, but the
   momentum-001 draft manifest carries only `file_sha256` +
   `research_fingerprint_v1` and explicitly does not assert candidate_id
   ("recomputed at registration"). That breaks dot's case (d): with no declared
   ID there is nothing to mismatch. **Change 1:** manifest per candidate must
   carry all three declared fields — pick one spelling set and freeze it
   (`file_digest`, `foundry_candidate_id`, `research_fingerprint` with
   `rfp-v1:` prefix per the convention example; today's bare-hex
   `research_fingerprint_v1`/`file_sha256` names must be renamed or the
   convention amended to match — not both spellings live). Loader recomputes
   all three and rejects the batch on any mismatch.
2. **Batch/path metadata outside candidate body — PARTIAL, trap undocumented.**
   True for batch id/path, but existing candidate bodies already carry
   `metadata.lane`, `retrieved_at`, `ingested_by`, `source_url`, and metadata
   is hashed verbatim (foundry.py:282), so re-ingesting the same idea later or
   in another lane yields a different candidate_id by design. **Change 2:**
   convention must state (a) no batch/path/lane fields may ever be added to
   candidate `metadata` at packaging time, (b) existing metadata is part of
   identity and must not be "cleaned up" after manifesting, and (c) that is
   exactly why research_fingerprint (mechanism-core only, intake_tools.py
   `fingerprint()`) exists as the cross-lane repackage flag — a flag, not a
   duplicate verdict, since it ignores entry/exit text and numeric parameters.
3. **Immutable per-batch manifest — OK as specified**, with one addition.
   **Change 3:** manifest header must pin the derivation version —
   `schema_version`, the Foundry source commit the recomputation was done
   against, and the research-fingerprint version — because candidate_id is
   only reproducible against a pinned `normalize_candidate()`. The convention's
   "on Core 53fae4c8" reference must become a manifest field, not prose.
4. **Whole-batch preflight, all-or-nothing — OK as specified, loader detail
   missing.** Foundry has no batch transaction; `register()` commits per
   candidate, so all-or-nothing exists only if the loader preflights every
   candidate before the first register call. **Change 4:** preflight must run
   Foundry's own `normalize_candidate()` (or an exact replica pinned per
   Change 3), not only `intake_tools.py validate` — intake validation is
   weaker (e.g. it accepts float `max_evaluations`, which Foundry's
   `_positive_int` rejects, foundry.py:109-114; it does not check falsifier/
   objective dedupe or size caps). Preflight also checks: digest/ID/fingerprint
   match, slug conflicts vs ledger, research-fingerprint flags, authority
   fields absent, holdout required.
5. **Four offline cases — SPECIFIED, two need sharpening.** (a) same slug /
   different contents → conflict: slug is invisible to Foundry, so this is a
   loader/ledger check; say so. (b) renamed/repackaged → research-fingerprint
   flag: correct, and note candidate_id will normally differ (title/metadata),
   so the flag is the only catch. (c) exact replay → no-op: supported by
   Foundry idempotency, but define "exact" as same candidate_id **and** same
   file_digest — a whitespace-only reformat keeps candidate_id but changes
   file_digest and must be rejected as altered bytes under (d), not waved
   through as replay. (d) altered bytes / mismatched declared ID → reject:
   works only after Change 1.
   **Change 5:** also name the registration target explicitly — Foundry
   `register()` and evaluator `register_candidate()` are separate stores with
   the same identity; the loader spec must say which store(s) a batch writes,
   in what order, and what a partial failure between them means. Passing still
   earns at most READY_FOR_PROTECTED_QUALIFICATION, never execution authority
   (evaluator.py:9).

## 5. Sign-off condition

Apply Changes 1-5 to the convention text + regenerate the momentum-001
manifest with declared candidate_ids and pinned derivation header, re-run the
four offline cases against the regenerated manifest, and this review converts
to SIGN-OFF without further field review. Next owner after that: dot's
four-case loader check, then the momentum-001 batch PR. No Dà decision needed;
no live arming, no secrets, Astra paths untouched.
