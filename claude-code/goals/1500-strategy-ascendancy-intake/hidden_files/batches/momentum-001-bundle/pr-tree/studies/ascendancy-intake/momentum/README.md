# ASCENDANCY intake — momentum lane

Research-only candidate hypotheses for the ASCENDANCY Foundry. Nothing here
is registered, backtested, qualified, or authorized to trade:
`execution_authorized=false` on every candidate and in the manifest, and
passing intake/registration earns at most `READY_FOR_PROTECTED_QUALIFICATION`,
never execution authority.

## Convention (revised 2026-12-15)

- One JSON per candidate in this directory; the filename slug is a readable
  label only, never a ledger key.
- Each batch ships one immutable manifest, `manifest-<batch-id>.json`
  (here: `manifest-momentum-001.json`, 25 candidates), write-once and never
  edited in place; corrections ship as a new batch.
- Three distinct identity fields per candidate, all in the manifest and all
  recomputed by the loader, none trusted as supplied:
  - `file_digest` — sha256 of the exact candidate file bytes.
  - `foundry_candidate_id` — recomputed via Foundry's own
    `normalize_candidate` derivation (sha256 of the canonical JSON of the
    normalized semantic body).
  - `research_fingerprint` — versioned (`rfp-v1:<hash>`) cross-lane/batch
    identity for flagging repackaged ideas; a flag for review, not a
    near-duplicate verdict.
- Batch/path metadata (batch id, lane, file path) lives in the manifest
  only, outside candidate bodies, so it cannot silently change candidate
  identity.
- Before any registration writes, the loader preflights the whole batch
  against the existing ledger — all-or-nothing, no partial registration.
  Minimum offline cases: (a) same slug, different contents → conflict,
  batch rejected; (b) renamed/repackaged same idea → flagged via research
  fingerprint; (c) exact batch replay → no-op; (d) altered bytes or
  mismatched declared ID → batch rejected.

Registration itself is a separate step: a loader reads the manifest and
submits each candidate to Foundry programmatically. Committing these files
does not register anything.
