# EXPORT MANIFEST 2026-12-31 — fresh-delta fix (owner order "Fix it" 07:19 CT)

State: 20,175 records, invocable headline 2,358 (records != invocable !=
unique capabilities; auditable handoff reconciles 2,333, unique est. 2,084).

## Push-all batches
- Batch 0 landed earlier: commit 9bfa15b5.
- Batch 1 landed 2026-12-31: commit 0bcc074ff0f2324b7a62b0a78949816978a2679d
  (invocable-registry + wave9 candidates parts 0-8).
- Batch 2 approval timed out — NOT pushed, not retried. Batches 2-8 staged in
  pushall-stage/. Resume on owner tap: `python3 ultra/tools/pushall.py 2`

## Broken wave-6 delta — superseded
`delta-20261231T034900Z`: 91/370 parts missing locally, never uploaded
(part0182-0248, part0252-0275), cannot reassemble. 90/372 links published,
expire 2027-01-02 — do not rely. Local present parts (279) deleted
2026-12-31 (14.6GB) after source tree retained; meta/filelists/upload-log kept.

## Fresh delta (segmented, quota-safe)
Single-archive build hit workspace disk quota at part0110 (5.77GB) despite
48G df-free; incomplete parts deleted. Rebuilt as 4 balanced segments
`fresh-delta-20261231T135317Z`, scope = everything since
full-delta-20261230T214330Z: 279 entry dirs (union verified, no overlap,
none missing) + segment-0 small trees. All segments zstd-verified,
reassembly SHA-256 recorded in ACCESS.md:
- seg0: 105 chunks, 5,474,777,874 bytes, sha b424fde6...67fb
- seg1: 70 chunks, 3,637,119,530 bytes, sha 522d487f...2a10
- seg2: 69 chunks, 3,588,712,535 bytes, sha 8dea100e...cd39
- seg3: 65 chunks, 3,405,867,254 bytes, sha 54d49081...469a
Total 309 chunks + 8 meta = 317 files.

Upload: seg0 60/107 linked (expire 2027-01-02 ~14:41-14:46Z); next batch
approval timed out — NOT retried. Remaining 257 files, 9 batches of 30.
Resume on owner tap/always-allow, per segment:
`python3 ultra/tools/upbatch_fresh.py snapshots/fresh-delta-20261231T135317Z/segment-N 30`
then `python3 ultra/tools/build_fresh_access.py`, push ACCESS.md +
this manifest, comment Issue #5, delete linked local chunks, report GB freed.

## Deletions this cycle (verified-redundant only)
390 part files, 20,366,182,278 bytes (18.97 GiB): broken-delta present parts
(source retained, archive unreassemblable) + incomplete single-archive parts.
No sole copy deleted. Disk after segment builds: 52G free / 150G (df).

## Only-on-VM accounting
- Fresh-delta segment chunks not yet linked (257 files): sole archive copy
  until uploaded; source tree also retained.
- Activated venvs: rebuildable from pins in seg0; kept, entrypoints run locally.
- References tree: Dec29 501 + full-delta 404 + fresh-delta segments = entirety
  once fresh links complete.
- Durable private storage NOT done: T-001 Releases move needs owner-auth
  workspace; repo public per owner 2026-12-30 decision. Link expiry Jan 1-2
  for Dec29/full-delta, Jan 2 for fresh seg0 partial.
