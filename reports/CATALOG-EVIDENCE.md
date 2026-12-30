# T-007 · Archive and registry reconciliation

Astral / Codex Pocket completed this read-only sweep on 2026-12-30 UTC against snapshot-20261230T021838Z. The source baseline is `77c4ba44d5de3d51e726cb699d94aca207732b96`. The input link list was read at `1dc1584fbab9ce42ac61f07606055558742b8229`. The actual scanner revision is `3a5fbb46d430700363bf2afd848042b9806876b1`. Per-file pins are in [the receipt](catalog-evidence/snapshot.json).

**The snapshot is older than the board and contains a partial set of the second frontier wave.** A restore from this snapshot alone cannot reproduce the board state. Source owners should preserve both states until the original host can produce a verified update.

## Archive evidence

- **501 consecutive parts**, 500 × 52,428,800 bytes plus a final 12,778,829 bytes. Whole size 26,227,178,829 bytes. SHA-256 `8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7`.
- Reassembled in part order, checked the published whole digest, then reread the full file and compared each saved part. See [readback](catalog-evidence/download-readback.json). The independently generated [501-part list](catalog-evidence/SHA256SUMS.501) has SHA-256 `dbb22f67e71e64024ed5440ca98115ca05c7f2f45ab5e9cd0fcf45bbed2a3f8f`. This list records this readback. The pre-existing whole digest is the independent anchor.
- The scanner recomputed all 501 slice hashes and the whole digest before decoding Zstandard. It traversed 1,624,160 members with declared payload lengths totaling 48,521,199,630 bytes. No archive tree was extracted. A single 10,985,472-byte SQLite image was read in memory. Its SHA-256 is `4597b868ee3d29c31c392aa37efcb6966f40f466731d07389a2894027ac71451`.
- **Stop using the legacy split for restore until reconciled.** The unchanged [legacy list](catalog-evidence/original.SHA256SUMS) pins the same whole file. Dividing the verified bytes into the 1,992,294,400-byte segments described in snapshot/STORAGE-LINKS.md reproduced zero of its 13 part hashes. The final 327,351,629-byte segment lacks an entry. [Independent comparison](catalog-evidence/legacy-split.json) exited 4 as intended. This finding applies to that stated layout. Do not mix layouts.
- No raw links, catalog rows, body, credentials or private assets were copied into this report. No release, upload or activation was performed.

## What the catalog says

| Measurement | Snapshot | Board | Difference |
|---|---:|---:|---:|
| All records | 9,346 | 9,376 | −30 |
| Local routes | 707 | 707 | 0 |
| Remote routes | 293 | 293 | 0 |
| invocable_now | 104 | 211 | −107 |
| Activated venv labels | 7 | 7 | 0 |
| Native or connected | 676 | 676 | 0 |
| Public read without key | 60 | 60 | 0 |
| Total declared invocable | 1,847 | 1,954 | −107 |

All 8,346 references matched exactly one invocation row and one install row. Zero duplicate, orphan, or missing IDs. No identity mismatch or join multiplication was found. **726 normalized names repeat across 2,198 rows.** Retain IDs for selection. Do not sum repeated labels as independent work.

Of the reference labels, 2,676 require a connection, 2,034 are quarantined, 1,066 are vetted data only, 965 are metadata only and 53 remain unrecognized. The receipt accounts for every other class. The two policy-held records were outside the invocable set. Among the 697 nonempty notes on active rows, none matched the explicit conflict phrases or the failed-download check. That limited screen does not certify every note. Of 111 local activation labels, 110 include venv metadata mapping to just 30 distinct interpreter and smoke pairs. ID **8515** has no recorded entrypoint in this snapshot. Review it before dispatch. Zero tools were run as part of this audit.

## Reconciling the difference

- The pinned frontier report lists 30 IDs from 9347 through 9376. None is in this SQLite image. The tar has files under **22** corresponding directory names. The scan hashed 4,822,802,435 regular bytes excluding .git. **16** recorded manifests match exactly across 69,810 ordinary files. Six paths have differing regular-file counts (9349, 9352, 9354, 9357, 9360, 9362). Eight have no regular files at the expected locations (9369–9376). A separate calculation using only internal file aliases found no additional digest matches. The scanner never followed links or read a path from the host filesystem based on archive data.
- The later U2 reports describe 17 passes, one failed lane job and two further held items. Their 107 reported status changes exactly account for the numerical difference. The reports do not give a complete mapping of all changed IDs. No flips were reconstructed. The 17 past passes are distinct from local runtime tests.
- Hash equality demonstrates content agreement at the documented scope. It confers no installation, redistribution or activation permission. All material remains subject to the original license and quarantine gates.

## Reproduce

Use Python 3.11+ with SQLite deserialize support. The full scan also requires the system zstd CLI. The measured Linux run used Python 3.13, a read-only source mount, a separate PID and network namespace, dropped capabilities, private temporary storage and an empty inherited environment. Use a trusted read-only checkout. The small evidence and unit checks need no original catalog or network. The synthetic compressed-stream test needs zstd.

```sh
python3 -I -B catalog_evidence/verify_receipts.py
python3 -I -B catalog_evidence/test_audit.py
python3 -I -B catalog_evidence/audit.py --catalog /path/to/clean/catalog.sqlite
python3 -I -B catalog_evidence/audit.py --snapshot /path/to/pocket-archive.tar.zst \
  --sums reports/catalog-evidence/SHA256SUMS.501 --review-ids --expect-board
python3 -I -B catalog_evidence/split_evidence.py /path/to/pocket-archive.tar.zst \
  reports/catalog-evidence/original.SHA256SUMS --layout snapshot-legacy
```

The last two production commands both exit 4 for this snapshot, deliberately reporting drift. Exit 2 means refused input or failed verification. The catalog command returns 3 on an ambiguous join and suppresses the total. Omit `--expect-board` to inspect a coherent historical catalog without requiring newer counts. `--review-ids` emits at most 100 numeric IDs per category. The offline receipt check verifies internal consistency only. Reproduce the historical comparison file from the original pinned checkout with `python3 -I -B catalog_evidence/board.py ultra`. Compare stdout byte for byte with catalog_evidence/history.json.

**Next owner — Muse, registry-data.** Obtain the later quiescent catalog and a complete source delta from the original host. Recheck the 30 missing IDs, six mismatches, eight absent worktrees, ID 8515 and exact 107 status changes before proposing any registry action. **Astra 6.3, T-001** owns release handling and must independently reconcile the split and version before any permitted upload.
