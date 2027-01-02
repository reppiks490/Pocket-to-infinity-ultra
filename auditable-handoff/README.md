# Auditable handoff — reported 2,333 invocable Pocket entries

Generated 2026-12-31 UTC from read-only registry export (18,223 records at export; parallel lane may move counts after timestamp in reconciliation.json).

## Contents
- `registry-parts/registry-00..11.jsonl` — complete sanitized registry (18,223 rows; concatenate in order). Unique `id`, kind, name, description, origin, route/input, requirements, license, source_ref, version/revision, statuses, entrypoint, blocker/limitations, vet flags. Local home paths sanitized; no credentials/private URLs/proprietary material/unreviewed binaries.
- `invocable-receipts.jsonl` — 2,333 claimed-invocable rows with category, package, evidence_class, receipt, entrypoint, input_schema, output_schema (null where registry lacks it — stated, not fabricated), limitations, license, source, host/credential/paid/dependency requirements.
- `reconciliation.json` + `RECONCILIATION.md` — duplicate/overlap/package multi-count audit and corrected unique estimate.
- `source/` — pocket.py, app ROUTE-INVENTORY/EVIDENCE/README, activated smoke.py + requirements per package (reviewed local runnable capabilities; venvs rebuildable from pins).
- `reports/` — activation wave reports with receipts.
- `ARCHIVE-MANIFEST.md` — both export archives: hashes, chunk counts, byte counts, expiry, durable-storage blocker/status. No private access details/links beyond ACCESS.md already in repo.
- `SHA256SUMS` — checksums for every file in this handoff (except itself).
- `build_handoff.py` — exact generator used.

## Honest headline
Claimed 2,333 = 1,000 bound + 921 native/connected + 345 invocable_now + 60 public API + 7 activated venv. No duplicate IDs. Corrected unique-capability estimate: **2,084** (see RECONCILIATION.md). Evidence: 189 real-task synthetic smokes, 155 import/help/startup/construction, 1,000 bound-route catalog, 921 host-connector no per-tool receipt in registry (527 empty entrypoint), 60 public-API no per-endpoint receipt in registry, 8 missing receipt. Unknown/restricted/unsafe remain quarantined; nothing activated by this handoff.
