# EXPORT MANIFEST 2026-12-31 — push-all cycle (owner order 05:15 CT)

State: 20,175 records, invocable headline 2,358 (1,000 bound + 1,358 registry
rows; records != invocable != unique capabilities — auditable-handoff branch
reconciles 2,333, unique est. 2,084). Disk 54G free / 150G at cycle start.
Remote main head at cycle start: 308fc681 (wave8 complete).

## In git (main, verified)
Everything through wave8: downloads/smoke/register reports, candidates,
ULTRA-PROGRAM. Auditable handoff on branch model/claude/auditable-handoff-2333
(PR #93, commit 1e6b03b5).

## Staged to push (pushall-stage/, secret grep clean)
Wave9 enrichment (1,740 candidates parts 0-8, enrichment md/meta/json,
enriched split 6 parts sha256 64bc0931...af77), registry-state-20261231.json,
invocable-registry-20261231.jsonl, ULTRA-PROGRAM.md, EXPORT-CYCLE.md,
this manifest, ACCESS-DELTA-20261231.md. Push batch 0 approval timed out
2026-12-31 ~11:20Z — NOT pushed yet, resume on owner tap/always-allow:
python3 /tmp/pushall.py 0  (9 batches, ~1.2-1.5MB each)

## Archive bridge (temporary links, expire ~48h)
- Dec29 snapshot: 501/501 linked, sha 8372747c...c4bc7, expire ~2027-01-01
- Full-delta 20261230: 404/404 linked, sha 2274cd4e...4292, expire Jan 1-2
- Delta 20261231T034900Z: 90/372 linked (part0000-0089, expire
  2027-01-02 06:03-10:04Z), whole sha eee27de1...765c, zstd+reassembly
  verified. Resume: upbatch_delta.py 30 repeated from part0090, then merge
  ACCESS-DELTA into ACCESS.md + Issue #5 + final commit.
Durable private storage NOT done: T-001 Releases move needs owner-auth
workspace (gh) or owner web UI; repo public per owner 2026-12-30 decision.

## Only-on-VM accounting
- Wave7/8 download bytes + wave9 files: after delta snapshot, sole copy
  until next delta archive — do not delete.
- Activated venvs (~42G): rebuildable from pins in archives; kept because
  invocable entrypoints execute from them locally.
- References tree (~103G): quarantined downloads; Dec29/full-delta/delta
  archives cover through wave6+Infisical; wave7/8 portion uncovered above.
- Catalog backups in ultra/ (~491M, 32 files): superseded, in delta archive.

## Deletion gate (EXPORT-CYCLE.md)
Delete only verified-redundant: linked+hash-verified chunks after ACCESS
merge, duplicate staging, superseded backups. Never sole copy/unexported.
