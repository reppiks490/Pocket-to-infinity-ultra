# L05-V3-C — multi-segment anchored supplied-byte custody

Fixed offline synthetic audit of independently anchored segments for one
literal entity and one explicit caller expected interval. Distinct from
L05-A single anchored window and L05-B two same-anchor fork comparison:
this accepts multiple different anchor coordinates and determines whether
their independently verified supplied entries can be linked over a common
expected interval. Never choose among conflicting alternatives, bridge
gaps, infer history/authenticity/immutability/deletion/source completeness,
request external bytes, or perform registry/native/deployment.

Exact JSON request keys entity_id, anchor (sequence, entry_sha256),
expected_end, segments. Inclusive expected interval = anchor.sequence+1
through expected_end (safe-integer sequence domain inherited from A).
Each segment exact keys segment_id, chain, receipt_sha256. Chain is exact
original A request, same literal entity, explicit segment anchor,
expected_end and payload-bound entries. Segment window must be nonempty
and contained within expected interval. Segment ID nonblank unique Unicode,
max 256 codepoints per A. Empty expected interval permits only [].
For nonempty expectation an empty segment list is valid audit input and
reports the entire expected span unsupplied. No dense expansion.

Caller must supply SHA256 of full actual A canonical receipt (ASCII sorted
compact JSON, without LF) for every segment. Recompute exact pinned A
for each actual supplied payload byte request and match receipt digest.
Malformed request/receipt mismatch refuses. A well-formed incomplete
segment is reported unqualified (its actual first break, missing ranges,
anchored-prefix and counts) and contributes no entries to stitching,
even if its own anchored prefix is internally good. Every locally
complete A segment remains a local caller-anchor-relative statement only.

For complete segments, collect entries by absolute sequence. An overlap
agrees only if every canonical full entry row matches exactly, including
revision ID, previous digest, payload digest, entry digest and canonical
base64 bytes; same content alone is insufficient. Do not choose one of
conflicting rows. Disagreement marks entire coordinate contested; reuse of
one revision ID across different complete-segment coordinates marks all
such coordinates contested, even same payload. Output conflict digests,
segment IDs, coordinates and hashed reused revision identity, no raw
payload. Identical overlapping entries counted once in qualified coverage;
aggregate supplied row/payload budgets count all copies.

Each complete segment's explicit anchor is compared to expected caller
anchor if at that coordinate, or to the exact qualified entry at its
anchor coordinate. Wrong digest explicitly reported as anchor mismatch;
unsupplied or contested qualified predecessor is unresolved, not
silently assumed. Build sparse contiguous spans of unambiguous entries:
adjacent coordinates must link exact previous-entry digest to previous
qualified entry digest. Wrong adjacency splits, gap/contested/unqualified
coordinates split, never bridge. Each span is sourced from locally
complete caller-anchored A segments; only the initial exact linked
prefix can be marked anchored_to_expected. Later spans remain local
evidence, not qualified continuation of expected anchor. Separate
supplied_missing_ranges (raw supplied coordinate absence) and
qualified_missing_ranges (missing OR withheld/contested coordinates),
both sparse inclusive endpoints with exact counts; do not characterize
absence as deletion or source incompleteness.

Global complete_relative_to_expected_anchor requires all supplied
segments locally complete, exact expected coordinate coverage with no
conflicts, every adjacent link and segment anchor valid, no unresolved
anchor, and contiguous prefix reaching expected end. If extra broken
segment is supplied, global completeness is withheld even if other
valid segments cover all coordinates; anchored prefix count can still
reach expected end and first_break be null (the prefix itself is linked).
If empty expected interval and no segments, complete relative only to
the supplied empty window, no observed data. First_break on actual
prefix reports missing, unqualified, contested or wrong predecessor;
does not hide verified disjoint spans later. Actual source authenticity,
completeness, immutability and deletion flags always false.

Bounds: 16 segments, 4096 supplied rows, 2 MiB aggregate decoded payload
including overlap copies, each original A limit (2048 rows, 64 KiB
payload, 2 MiB per-chain payload, 4 MiB per-chain request), 6 MiB raw
CLI/canonical API envelope, 4 MiB output. Strict UTF8 JSON duplicate
keys, decimal/exponent/nonfinite and negative-zero metadata tokens
refused, original exact canonical base64. No raw payload echo or partial
result on malformed/refused request; static stderr JSON exit2.

Dependency integrity: literal revision_audit.py and payload-chain/
payload_chain.py both bounded exact size/SHA before compiling any A byte;
A independently loads its own root by same-byte verified gate. No
sys.path lookup or pyc/input-selected path. API entry rechecks pins.
Two known harmless synthetic mismatched dependency marker fixtures
refused before activation. Not compromised runtime protection.
Exact #111 parent 935adc5d8cd1cde0fd3a049c513fc3ec1bd5381a, root blob
4eac213dc3d6184688b74c96226310ffaf300994 SHA
d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5;
A blob ff8d54c5762786ab343e4450d26a6aded63244b7 SHA
eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710;
reviewed remote A ZIP 417b11f31b9606b1c44eefbcf4c85a9273e34f7216c2d61d6fdaaf7344ff9586.
Observed main 68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9,
claim #1 comment 8254528157. Exact original and A source/tests/fixtures
included unchanged in standalone ZIP only; publish new loose subtree
portable_lattice/l05/segment-custody/ only.

From extracted root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l05/segment-custody/test_segments.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest portable_lattice.l05.payload-chain.test_chain
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l05/test_revision_audit.py
python3 -B portable_lattice/l05/segment-custody/segment_custody.py < portable_lattice/l05/segment-custody/example.complete.json
python3 -B portable_lattice/l05/segment-custody/segment_custody.py < portable_lattice/l05/segment-custody/example.broken-link.json
python3 -B portable_lattice/l05/segment-custody/segment_custody.py < portable_lattice/l05/segment-custody/example.conflicting-overlap.json
```
API audit(request). Complete fixture exact overlap and stitched 1..4
to expected anchor; broken link fixture two individually valid adjacent
equal-payload segments with incompatible predecessor and absent expected
coordinate 3, only 1 globally anchored and disjoint local span 2.
Conflicting overlap fixture contested coordinate2, no choice; spans1
(anchored) and3..4 (unanchored), no global complete. Independent framed
digest oracle generates actual A valid segments; 100 seeded sparse
coverage/permutation cases, 40 seeded same-payload conflicting overlap
cases and fixed caps/refusals, no dense iteration of safe-integer gaps.
