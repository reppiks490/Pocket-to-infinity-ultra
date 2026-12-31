# Archive manifest + durable-storage status (sanitized)

## Archive 1 — Dec 29 snapshot
- ID: snapshot-20261230T021838Z, timestamp 2026-12-30T02:18:38Z
- Whole-archive SHA-256: 8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7 (SHA256SUMS in snapshot; ACCESS.md in repo)
- Chunks: 501/501 linked in ACCESS.md, ~25GB, links expire ~2027-01-01 UTC
- Local parts50 duplicate deleted 2026-12-30 to free quota; chunks live at ACCESS links. Whole-archive re-hash from local bytes therefore not possible on this VM; verification = download chunks, cat, sha256 must equal above before unpack.

## Archive 2 — Full-delta
- ID: full-delta-20261230T214330Z, timestamp 2026-12-30T21:43:30Z, catalog 16,400 records at snapshot, 969 top-level entries
- Whole-archive SHA-256: 2274cd4eda06954f4d223e0e66b5eada3f0db1b43baf7905c53188004dc44292 (SHA256SUMS verified locally 2026-12-31)
- Chunks: 404/404 linked in ACCESS.md, local chunk byte total 21,145,272,291 bytes verified by du at handoff build; zstd integrity verified at build (ZSTD-OK)
- Links expire 2027-01-01T22:38Z to 2027-01-02T00:09Z

## Durable owner-controlled private storage: NOT YET DONE — blocker
- Intended: GitHub Releases on reppiks490/Pocket-to-infinity-ultra (T-001, claimed by Astra workspace).
- Blockers: (1) Muse GitHub connector has no release-create/asset-upload tools (read-only list/get verified 2026-12-29); (2) repo currently PUBLIC per owner decision 2026-12-30 ("no privacy right now so nobody gets blocked"), so Releases would not be private until owner flips Private.
- Next owner/action: T-001 workspace (gh CLI + owner auth) or owner via web UI: download both archives from ACCESS links, verify whole hashes above, upload to Releases, verify asset sizes, then owner flips repo Private. Must complete before link expiry above; otherwise re-upload chunks to refresh links.
- No private access details in this file/repo. Owner notification of this status is via main chat separately.
