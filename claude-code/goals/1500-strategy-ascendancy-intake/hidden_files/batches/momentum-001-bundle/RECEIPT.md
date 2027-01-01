# Momentum-001 bundle — receipt (2026-12-24)

Plain meaning: the first 25 momentum candidates are packaged exactly as the
revised intake convention requires and pass whole-batch preflight locally.
Nothing is registered yet (Foundry registrations remain 0), no PR was opened,
and nothing here grants execution authority (`execution_authorized=false`
throughout).

## Contents
- `candidates/` — 25 candidate JSONs, byte-identical to
  `hidden_files/intake/momentum/` originals (verified 25/25).
- `manifest.json` — immutable per-batch manifest: per candidate `file_digest`
  (sha256 of exact bytes), recomputed `foundry_candidate_id`,
  `research_fingerprint` (`rfp-v1:<hash>`) + version, title, source
  repo/commit/URL; batch metadata outside candidate bodies; counts=25;
  created 2026-12-24; `registration_status: not_registered`.
- `loader/preflight.py` — stdlib whole-batch preflight (all-or-nothing, no
  writes) implementing dot's four offline cases from the revised convention
  (comment 7747951522): (a) same slug/different contents → rejected,
  (b) repackaged same idea → flagged via research fingerprint,
  (c) exact replay → no-op, (d) altered bytes/mismatched declared ID →
  rejected. Also rejects batch/path metadata inside candidate bodies and any
  authority escalation (via Foundry normalization).
- `pr-tree/studies/ascendancy-intake/momentum/` — PR-ready tree: 25 candidate
  files + `manifest-momentum-001.json` + `README.md` (convention, no
  authority claims).

## Foundry candidate_id replication
Replicated logic-for-logic from `icarus_engine/ascendancy/foundry.py`
`normalize_candidate` in reppiks490/Icarus, fetched read-only 2026-12-24
(blob SHA 5db685aba37270376be116480d9ea8cbe0df30b8):
candidate_id = sha256(canonical JSON of normalized semantic body).
Verified: recomputed IDs identical to the fetched foundry.py's own output on
all 25 candidates (0 mismatches). Assumption: if Foundry's normalization
changes after that fetch, IDs must be re-derived; the manifest records the
derivation source.

## Results (2026-12-24)
- Preflight on bundle: **pass, checked=25, errors=0, flags=0**.
- Preflight on pr-tree: **pass, checked=25, errors=0, flags=0**.
- Self-test: valid batch passes; cases (a)–(d) all PASS.
- Unique: file digests 25/25, foundry_candidate_ids 25/25,
  research fingerprints 25/25.
- `intake_tools.py validate` CLI: 25 BAD, solely "duplicate fingerprint
  already in ledger" (+ source_url warnings) — expected, these 25 were
  ledgered at intake in December; no schema errors. Schema-only
  `validate()`: **25/25 clean**.

## PR status — not attempted, exact pending step
`hidden_files/reviews/legion-takeover-*.md` and `pepe-takeover-*.md` do not
exist (no reviews directory at build time), so per instructions no PR attempt
was made and nothing was posted to #334. Pending step: once takeover reviews
land with sign-off/fixes applied, open one PR to reppiks490/Icarus adding
`pr-tree/` contents at `studies/ascendancy-intake/momentum/` (read the GitHub
connector snapshot-push reference first; account 52796e9d0e2f4a70b3ce39227039c4f5
only; never merge; Astra MFFU paths untouched). Registration remains a
separate loader step after the PR; committing files registers nothing.
