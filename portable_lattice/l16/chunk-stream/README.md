# L16 V3-A: ordered chunk-seam JSONL quarantine

An offline bounded producer of partition-invariant exact-byte receipts. Useful
when a caller already has ordered pieces of one JSONL source and needs to
validate their conservation and classify physical records without joining a
raw source buffer or exposing parsed values.

From the source ZIP root, run:

```sh
python -B -m portable_lattice.l16.chunk-stream.stream_quarantine < portable_lattice/l16/chunk-stream/example.json
python -B -m unittest -v portable_lattice.l16.chunk-stream.test_stream
```

Input is one strict UTF-8 JSON object with exact keys `total_bytes`,
`source_sha256`, and `chunks`. Chunks are an ordered array of objects with
exact keys `offset` (zero-based byte), `length` (positive byte count),
`sha256` (lowercase 64 hex), and `base64` (canonical standard padded
base64). Empty source has zero chunks. No empty chunks, holes, overlapping,
repeated or reordered offsets, unknown fields, duplicate JSON keys, decimal/
exponent numbers, negative zero metadata, invalid UTF-8 or noncanonical
base64. All chunk and complete source declarations must match. Error is one
stable JSON error, nonzero status 2, with no partial result.

Output includes complete source digest and byte count, exact counts and
ordered per-line `line` (one-based), `offset`, `length`, `sha256`,
`status`, and rejection `reason` only. LF is the physical delimiter;
line hashes include LF and any preceding CR. A final unterminated nonempty
line is retained. A terminal LF does not create an extra line. UTF-8
decoding waits until a complete bounded physical line has been assembled;
thus seams may fall inside a UTF-8 sequence, between CR and LF, or anywhere
else. Lines at most 64 KiB use the pinned reviewed L16 root classifier,
including its stable rejection precedence. Longer lines are hashed to their
end with `line_too_long` and are not parsed. No source payload, base64,
parsed records, private values, or chunk partition metadata are output.
The source and per-line SHA-256 bind supplied bytes only; they are not
authentication, privacy, independent completeness, or recovery proof.
Digests can be sensitive, especially for guessable contents.

Limits: 16 MiB source; 1 MiB nonempty chunk; 1,024 chunks; 20,000 physical
lines; 24 MiB UTF-8 JSON wire envelope; 8 MiB serialized result. The CLI
buffers the bounded wire envelope and parsed chunk manifest (not an
unbounded streaming transport); the scanner itself holds only a decoded
chunk, line hashes and at most 64 KiB of buffered current-line bytes plus
bounded receipt entries. No raw joined byte buffer is created. There is no
resume checkpoint, external data, filesystem read/write route, archive
recovery, registry, or deployment. New larger-domain inputs retain root
per-line semantics but are not claimed as accepted by the original root
2 MiB/10,000-line monolithic entrypoint.

Tests use synthetic data, all possible seams of a mixed UTF-8/CRLF/duplicate/
invalid-byte/unterminated fixture, one-byte pieces, seeded partitions,
independent bytes.split segmentation, root common-domain receipt projection,
exact cap acceptance and invalid inventory controls. Source fixture and
expected output are synthetic, fixed and persistent.
