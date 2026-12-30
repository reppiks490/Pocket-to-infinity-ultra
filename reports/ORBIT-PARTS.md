# Read-only snapshot reconciliation

Run these commands from a trusted checkout on Linux. The first reads local repository metadata. The second also reads an already staged directory of binary chunks. The directory must remain idle while the command runs.

```sh
python3 -IBS pocket.py pilot parts
python3 -IBS pocket.py pilot parts --parts-dir /absolute/path/to/staged-chunks
python3 -IBS tests/test_orbit_parts.py
```

No network requests, provider checks, credential use, artifact writes, extraction, activation, or release uploads occur. The checker never prints signed links, pathnames, exception details or source lines. A valid-looking link can still be revoked or inaccessible. This is a read-only aid for the T-001 transfer owner.

## The two layouts

The selected snapshot is `snapshot-20261230T021838Z`. Its whole compressed archive SHA-256 is `8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7`.

- `ACCESS.md` describes 501 chunks with four-digit indices. The checker compares header counts, snapshot identity, whole pin, target paths, indices and UTC expiry labels. Missing ranges are inclusive. The contiguous prefix counts indices from zero until the first gap. A duplicate-target group lists indices sharing the same literal storage path, ignoring the query string. No link is opened.
- `snapshot/SHA256SUMS` describes the same whole archive and an older 13-part layout with three-digit indices. The checker verifies the whole pin and old index set. Those 13 hashes cannot establish integrity of the 501 current chunks. The compatible per-chunk checksum count is zero.
- The initial Orbit checkout at `40e3f87147aac02f4ae0dcc49da116c98266f04c` listed 280 distinct contiguous indices, ranging from 0000 through 0279. The remaining 221 indices spanned 0280 through 0500. Listed expiries ranged from 2027-01-01 04:08:54 UTC to 12:32:14 UTC. This describes the local index at that revision. No claim is made about bytes at the remote destinations.

## Reading results

| Status | Meaning |
| --- | --- |
| UNAVAILABLE | An input is missing. This is expected when a distribution intentionally excludes access material. |
| INVALID | An input failed format, identity, consistency or file-safety checks. Review the fixed issue codes. |
| INCOMPLETE | The index has gaps or expired entries, or the selected local directory has missing data. |
| READY_FOR_LOCAL_CHECK | Metadata is complete and its timestamps are current. No local archive verification has occurred. |
| VERIFIED | All 501 local chunks were read and the complete compressed stream matched the pinned digest. Already staged bytes can verify after link expiry. |
| HASH_MISMATCH | The complete local stream disagrees with the pin. Stop and investigate without extracting, publishing or executing it. |

The CLI exits zero for an incomplete inventory as well as ready and verified states. Always test the report status itself. Missing or invalid metadata prevents a top-level VERIFIED verdict, even if the independent local byte check passes. Neither status nor digest authorizes restoration.

## Streaming checks

The checker examines only `pocket-archive.tar.zst.part0000` through `pocket-archive.tar.zst.part0500`. It rejects unexpected files sharing the part prefix. Every nonfinal chunk must be exactly 52,428,800 bytes. The final chunk must be 1 through 52,428,800 bytes because this metadata has no exact final length. The pinned whole digest binds the exact contents. With a gap, `local.observed_sha256` represents all present parts concatenated in numeric order, skipping absent indices. This partial digest is for comparing repeat reads of the same subset. Empty input produces a null digest.

No reassembled file is created. Reads use at most 1 MiB per block. Metadata files are limited to 2 MB each and staged directories to 4,096 entries. Directory descriptors, no-follow opens, regular-file and hard-link checks, and repeated identity checks reject suspicious paths and common concurrent changes. Use a trusted static filesystem. These checks cannot guarantee an atomic snapshot under adversarial filesystem behavior.

Ten synthetic tests passed under Python 3.12.14 and 3.13.5. They include a miniature complete stream, missing middle chunk, altered bytes, malformed metadata, duplicate and expired links, linked files and concurrent mutation. No full production archive was available for a whole-stream check.
