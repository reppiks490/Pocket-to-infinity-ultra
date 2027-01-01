# Expiry audit 2026-12-31 18:40 CT — Pocket archives

## Plain answer
The ~26GB work is NOT only on expiring links. Source bytes are still on this VM
(references/downloads 1,056 dirs, catalog 21,915 records verified via pocket.py counts,
disk 53G free/150G). If links expire tonight, other workspaces lose download access;
the data itself survives locally. Sole-copy risk = this VM dying before a re-upload /
GitHub Releases move lands. That is the real risk, and it is why refresh matters.

## What expires when (CT)
- Dec29 body: 501 chunks, ~25GB, ACCESS.md 501/501 linked.
  Earliest expiry 2027-01-01T04:08Z = **Dec 31 22:08 CT tonight**; latest ~Jan 1 07:30 CT.
  Local chunks: DELETED (verified-redundant at the time); source tree retained.
- Full-delta: 404 chunks, ~20GB, 404/404 linked.
  Expiry 2027-01-01T22:38Z–2027-01-02T00:09Z = **Jan 1 16:38–18:09 CT**.
  Local chunks: DELETED; source retained.
- Fresh-delta (Dec31): 4 segments, 309 chunks planned, 60/317 files linked
  (seg0 part0000-0059, expire ~Jan 2 08:41 CT). Remaining per dry-run:
  233 files, 10.90 GiB. **NEW FINDING: segment-2 part0000–0023 (24 parts) missing
  locally, no upload log** — seg2 cannot reassemble; source retained, segment must
  be rebuilt before upload. Seg0/1/3 complete locally (105/70/65 parts, no gaps).
- Broken wave-6 delta: superseded, do not rely (91 parts missing, 90 links expire Jan 2).

## GitHub / T-001
ACCESS.md in repo-brain lists 501/501 + full-delta links; T-001 claimed by Astra
workspace, Releases move still pending (Muse connector cannot create releases;
repo public per Dà 2026-12-30, so Releases would not be private until flip).

## One-tap fix (staged, no cards fired)
1. Rebuild fresh-delta segment-2 from retained source (quota-safe segment script).
2. One approval upload of ALL remaining fresh-delta files:
   `python3 ~/workspace/proactivity/2026-12-31-one-approval-finisher/finish_uploads.py --run`
   (dry-run verified: 233 files / 10.90 GiB before seg2 rebuild; ~257 after).
3. For Dec29+full-delta expiry: rebuild entirety as segmented archive from source
   (same segment pattern, ~45GB, disk-checked) and one-approval upload, OR
   T-001 workspace downloads tonight before 22:08 CT and uploads to Releases.
4. Then ACCESS.md merge + Issue #5 comment (draft staged alongside), delete
   verified-redundant chunks only after links merged.

Do not fire until Dà taps the option — one card, Dà present.
