# L16-V3-B — exact supplied-prefix rehash and JSONL resume

Fixed offline synthetic integrity/physical-line classification receipt.
Unlike L16-V3-A, checkpoint an intermediate prefix without marking its
unterminated last physical line complete; later reconstruct actual prefix
from supplied bytes, then continue the exact reviewed chunk-stream scanner.
This is safe replay, not O(1) persisted SHA state, filesystem resume,
storage service, missing-byte recovery, provider access, arbitrary
execution or performance claim. Prefix bytes must be supplied again.
Nothing reads or writes external data; no native/registry/deployment.

Two fixed CLI operations:
```json
{"operation":"checkpoint","prefix":{"total_bytes":0,"source_sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","chunks":[]}}
```
and exact object `{"operation":"resume","prefix":{...},"checkpoint":{...},
"total_bytes":...,"source_sha256":"...","suffix_bytes":...,
"suffix_sha256":"...","suffix_chunks":[...]}`.

Prefix object is same exact V3-A envelope keys. Each chunk has exactly
offset (zero-based absolute byte), length (positive integer), sha256
(lowercase hex), base64 (canonical standard padded). Prefix starts at 0;
suffix starts at verified prefix cursor, declared suffix length and
digest checked separately; total UTC-independent physical bytes and full
SHA checked. No empty chunks, holes, overlaps, repeated offsets, reordered
chunks, missing bytes relative to supplied declarations, altered chunk
digest or malformed/ambiguous base64. Empty prefix/suffix each has zero
chunks and exact SHA of empty bytes. Exact strict JSON, duplicate-key
refusal; integer metadata only, no decimal/exponent or -0 lexical tokens;
programmatic API receives already decoded integers, not original tokens.

Checkpoint stores hashes/metadata, never raw bytes or serialized internal
SHA state. Fields: schema, exact root/stream source pins, prefix digest
and cursor, completed physical bytes/count and accepted/rejected counts,
completed receipt list SHA over canonical sorted-key ASCII JSON (no LF),
pending line length/hash/buffered byte count/over-limit flag. Completed
means ended by physical LF. Nothing calls scanner.finish at prefix cursor.
A split between CR/LF or inside UTF-8 is retained as pending bytes until
the actual suffix arrives. A partial overlong line has hash/length but
zero retained payload buffer, matching upstream. Terminal LF creates no
extra line; only actual complete-source finish emits final nonempty
unterminated line. Empty source yields no physical records.

Resume rehashes and replays prefix into a fresh pinned _Scanner, checks
complete exact checkpoint primitive values and types before suffix scan,
never trusts a supplied SHA continuation state. Continues the very same
in-memory scanner with each verified suffix chunk; exact full-source
digest and physical-line byte conservation required before result. Output
schema, cursor, SHA of recomputed checkpoint canonical JSON (no LF), and
nested audit exactly equal V3-A normal stream receipt. Output only
hashes/counts, status/reason, ordinal/offset/length; no raw source,
base64, decoded records or private payload. Hashes may still be sensitive
for guessable source bytes. A caller who changes bytes and all declared
hashes can generate a different self-consistent receipt; not external
authentication, independent completeness or persistence. Fail closed with
fixed sanitized error on stderr exit2, no partial stdout.

Limits inherited from V3-A: complete source <=16 MiB, nonempty chunks
<=1 MiB, combined prefix+suffix <=1024 chunks, <=20,000 physical lines,
24 MiB UTF-8 wire/canonical API envelope, 8 MiB serialized result.
Original per-line length <=64 KiB is parsed; record/payload bounds and
rejection precedence inherited. The CLI buffers bounded wire metadata,
not an unbounded streaming transport. No joined raw source is built.
Original root monolithic entrypoint has 2 MiB / 10,000-line cap, so
comparisons only on common-domain inputs; one larger-domain stream case
explicitly records original refusal, not false parity.

Dependency integrity: literal sibling quarantine.py and
chunk-stream/stream_quarantine.py both exact bounded size/SHA checked
before compiling either, no pyc, no dynamic source path. Fixed reviewed
stream's only project import resolves to the exact in-memory verified
root, with no global sys.modules insertion or input-selected import.
API entry rechecks disk pins; known harmless synthetic mismatched source
marker refused before activation for each dependency. Not a claim to
withstand compromised interpreter or modification of this source itself.

Exact #83 parent 4e9857e4ec9c80b0f3d439f28ec44edc32237c7c; root Git blob
a079c03bc89dfa470a80cede7d726d7414058ee0 SHA
7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0;
stream Git blob 66d6403d0ba7f8df6ca238ab052a6c3d2c13e22a SHA
9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d.
Pinned verified remote V3-A ZIP SHA
f1b202b087a328dc142aa13fe73a2791534c071752be437f47aa5efb9a683987.
Observed main 92e4fc9aec84102955d30841349fed71e428e602,
claim #1 comment 8253547934. Original dependencies/tests/fixtures
unchanged in standalone ZIP only; new loose publication scope
portable_lattice/l16/stream-resume/.

From extracted source root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l16/stream-resume/test_resume.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest portable_lattice.l16.chunk-stream.test_stream
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l16/test_quarantine.py
python3 -B portable_lattice/l16/stream-resume/stream_resume.py < portable_lattice/l16/stream-resume/example.checkpoint.json
python3 -B portable_lattice/l16/stream-resume/stream_resume.py < portable_lattice/l16/stream-resume/example.resume.json
```
API checkpoint(prefix), resume(request without operation), encode(value).
Actual 45-byte mixed synthetic fixture cursor12 after CR before LF, pending
12 bytes and 0 completed records; resumed audit 6 physical lines, 3 accepted,
3 rejected (blank, duplicate JSON key, invalid UTF-8), final unterminated
accepted. No raw outputs. 120 actual V3-A CLI comparisons; 119 original
monolithic CLI common-domain projections plus one larger-domain root
refusal. Independent physical line split, hashes, offsets, completed
receipt hash and pending state assertions for each. 46 all possible byte
seams, 60 seeded cases, 14 fixed endpoint/line-cap/partition controls.
