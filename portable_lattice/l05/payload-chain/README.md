# L05 V3-A: supplied-byte payload-bound revision continuity

A fixed offline audit of one caller-declared entity and its supplied events
relative to an explicitly caller-pinned anchor. No data retrieval, missing
byte reconstruction, source authenticity, historical immutability, deletion,
source completeness, arbitrary dispatch or live/native operation.

Run from this exact standalone source ZIP extraction root:
```sh
python -B -m portable_lattice.l05.payload-chain.payload_chain < portable_lattice/l05/payload-chain/example.json
python -B -m unittest -v portable_lattice.l05.payload-chain.test_chain
```

Request keys: `entity_id`, `anchor` (exact keys `sequence`,
`entry_sha256`), `expected_end`, `entries`. The inclusive declared
window is anchor.sequence+1 through expected_end. Anchor sequence can be
zero; end can equal anchor (empty window). Positive event sequence and
nonempty entity/revision IDs preserve the pinned L05 root's domain:
sequence <= 2^53−1; IDs <=256 Unicode code points, no lone surrogate.
Every entry has exact keys `sequence`, `revision_id`,
`payload_base64`, `payload_sha256`, `previous_entry_sha256`,
`entry_sha256`. Supplied bytes can include nulls, invalid UTF-8 and empty
payloads; base64 must be canonical standard padded representation.
All digests are lowercase 64-hex. Source order is not evidence; declared
sequence drives deterministic ordering. Raw JSON duplicate keys, float or
exponent tokens, negative zero and nonfinite values are refused.

## Digest contract

Compute payload SHA-256 over exact decoded bytes. Entry SHA-256 is over
this domain-separated binary message (no textual hex in digest fields):

1. ASCII literal `pocket.lattice.l05.payload-chain.v1` then one NUL byte.
2. Four-byte unsigned big-endian UTF-8 byte length of entity ID, then ID
   UTF-8 bytes.
3. Eight-byte unsigned big-endian declared sequence.
4. Four-byte unsigned big-endian UTF-8 byte length of revision ID, then
   ID UTF-8 bytes.
5. Eight-byte unsigned big-endian decoded payload byte length.
6. 32 raw payload SHA-256 digest bytes.
7. 32 raw previous-entry SHA-256 digest bytes.

API `entry_digest(entity_id, sequence, revision_id, payload_bytes,
previous_entry_sha256)` computes this exact digest. No normalization,
encoding conversion or approximation of payload bytes. Anchor SHA is
supplied, never inferred or synthesized by the audit.

## Evidence interpretation

The old root L05 coordinate audit runs on the **declared** payload digest
projection and declared window, preserving exact gap/conflict/repeat
semantics and producing counts plus canonical receipt SHA-256. This new
audit independently checks actual decoded bytes, entry digests and links.
A legacy-coordinate receipt can be consistent while the actual payload
digest is wrong. Duplicate coordinates (even identical rows), conflicting
revision IDs anywhere in the supplied window, or payload/entry digest
errors make coordinates invalid for a chain. Retaining a conflict across
the whole supplied window can invalidate an earlier coordinate; not a
single-pass chronological truth claim.

The anchored prefix begins only immediately after the supplied anchor,
with an exact previous digest match and consecutive self-valid coordinates.
First break is the earliest missing coordinate, invalid coordinate, or
mismatched link. A later internally linked span can be reported as
self-consistent, explicitly unanchored; no gap, invalid coordinate or
wrong link is bridged. Gap ranges compressed even at extreme sequence
bounds. Counts preserve expected=observed+missing and
observed=anchored+unanchored self-consistent+invalid; identical duplicates
remain counted separately as supplied extra rows. Payload bytes are never
included in the report. Diagnostic failures are valid exit-zero reports,
while malformed/overlimit declarations refuse with exit 2 and sanitized
stderr JSON, no partial stdout.

**Security boundary:** SHA-256 binds supplied content, not identity or
historical truth. A malicious producer can recompute a different suffix
from the same known anchor and pass this internal consistency check.
Changing the caller's anchor changes the question. A wrong-anchor chain
whose first previous digest differs from the expected unchanged anchor
is detected, even if every later hash has been recomputed. No signatures,
independently pinned tip, immutable ledger, deletion or privacy proof.
Hashes and identifiers can themselves be sensitive. Synthetic only.

Limits: 2,048 rows; 64 KiB decoded payload each; 2 MiB aggregate decoded
payload bytes; 4 MiB raw and canonical request; 2 MiB serialized result.
The JSON envelope is bounded-buffered and data are not fetched from
external sources. No provider, files/credentials, registry, arbitrary
commands, installs or deployment. Root coordinate audit dependency is
pinned exact and unchanged. Before activation, the new entrypoint reads
the literal sibling revision_audit.py, validates its hard-coded SHA-256,
and compiles only those exact verified bytes. Modified or missing dependency
refuses before code activation (exit 2, pinned_dependency_mismatch); no
request selects a path or code, no import-path/cached-bytecode substitution.

Verification: independent struct.pack framing oracle, NUL/invalid UTF-8/
Unicode/empty/max payload, actual old-root/new CLI boundary comparisons,
100 seeded gap-span cases, payload tamper, recomputed wrong anchor,
known-anchor alternate suffix limitation, duplicate/conflict and link
break controls, exact caps and refusals, disposable modified/missing dependency refusal
before a benign marker can execute; deterministic ZIP/member hashes
and exact synthetic example replay.
