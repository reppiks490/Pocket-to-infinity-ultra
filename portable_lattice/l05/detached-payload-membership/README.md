# L05-V3-G — detached selected-payload membership

Fixed synthetic-only ordinary supplied revision-chain diagnostic. C requires
all actual segment bytes; E binds selected physical evidence to full C;
F compares two complete windows. Here a **complete actual C producer**
can generate a metadata skeleton and a separate fixed verifier checks it
with only explicitly selected payload bytes against an independently
caller-pinned anchor AND tip. This is not authentication, immutable history,
signatures, a privacy or anonymization tool, hidden-byte verification or
recovery, external source completeness, or a real data/provider operation.

Two literal entrypoints, no generic dispatch:
- `make_witness.py`: exact {custody_request,custody_stdout_sha256,
  expected_anchor,expected_tip,selected_sequences}. Complete original C
  request and SHA256 of actual C canonical stdout INCLUDING final LF;
  explicit anchor and tip objects {sequence,entry_sha256}. Nonempty span
  of 1..2048 contiguous coordinates. Selected sequence list 1..64 unique
  in span, normalized by numeric order. Same source anchor and end
  required, actual anchored-prefix end digest must match independent
  caller tip. C/A/root all literal exact size/SHA preflighted along
  with fixed own common serializer/frame helper; exact held original
  buffers staged privately, literal C CLI -I -B, minimal environment,
  timeout30s, canonical output and exact receipt matched.
- `verify_witness.py`: exact {witness,expected_witness_sha256,
  expected_anchor,expected_tip,expected_selected_sequences,selected_payloads}.
  Witness exact canonical sorted ASCII JSON SHA256 WITHOUT LF; explicit
  anchors and sorted expected selection supplied independently by caller.
  selected_payloads exact ordered {sequence,payload_base64} only for
  every nominated coordinate, no omissions/extras. No C sources needed
  by this detached verifier; literal common helper size/SHA preflight
  before same-buffer compilation, no external lookup or source path.

Producer independently checks all supplied actual payload SHA/length,
canonical overlap bytes, coordinate counts/segment anchors, then
constructs original full contiguous metadata frame skeleton. The witness
contains **literal entity/revision IDs, sequences, payload lengths,
payload SHA digests, predecessor and entry digests**, exact anchor/tip,
selected sequence list and C stdout hash. It intentionally exposes
metadata necessary for original framing, not anonymous and not safe for
private/secret/credential data. No raw payload bytes/base64 in witness.
Input examples are synthetic and public-safe. Digests may reveal
guessable low-entropy data. Caller separately provides selected bytes.

Both entrypoints validate the same exact original L05-A framed chain:
ASCII domain pocket.lattice.l05.payload-chain.v1 then NUL, uint32be
UTF8 entity length+bytes, uint64be sequence, uint32be UTF8 revision ID
length+bytes, uint64be exact payload length, raw 32-byte payload digest,
raw 32-byte previous entry digest. Every sequence contiguous, globally
unique revision ID, canonical lowercase SHA, strict original ID/domain.
Detached verifier recomputes all metadata-frame hashes and predecessor
links starting from caller anchor; final framed hash matches caller tip.
For selected coordinates only decode exact canonical padded Base64 and
check actual byte length and SHA against verified metadata skeleton.
Other payload sizes/digests are only declarations in pinned framing;
unselected actual bytes remain unverified even if declared empty.
Separate selected verified and hidden declared byte/coordinate counts,
not a full custody claim. No raw values or IDs echoed in verifier output.
The C receipt hash in witness is a provenance label; detached verifier
does **not** recompute or prove C execution. Self-consistent malicious
producer can create another chain only if caller accepts changed tip;
independently trustworthy pin management is outside tool scope.

Falsifier: two fully internally valid same-anchor chains with differing
suffix payload, each can pass A/C locally; unchanged independently pinned
tip rejects alternate producer and witness. Changed selected bytes,
noncanonical Base64, wrong/omitted selection or reordered/duplicate
metadata refuses. Partial two selected of three is only selective even
when declared frame chain complete. All selected qualifies only supplied
payload bytes, no real source trust. No hidden source material recovered.

Caps: existing C/A bounds, G producer 6MiB+1024 raw and canonical,
witness 4MiB canonical, verifier raw8MiB, output1MiB, producer output4MiB;
2048 coordinates,64 selected,64KiB per payload,2MiB total unique
declared bytes, safe positive sequences ≤2^53−1. No dense missing gap
iteration; invalid range/selection/bytes/receipt/pin yields sanitized
stderr exit2 and no stdout. Strict duplicate-key JSON, UTF8, decimal/
exponent/nonfinite/-0 metadata refusal. Trusted interpreter/stdlib/OS
assumed. No install, provider, registry, native, merge/deploy or
arbitrary dispatch.

Eight methods including twelve independent seeded original-frame controls,
exact 2048-coordinate and 64-selection caps near max safe integer,
64KiB payload and overcap, detached verifier with only two files and
no C sources, selected omission/tamper, altered suffix, exact pins and
benign marker tamper. Two exact CLI fixtures (producer and detached
verifier), test-first absent new entrypoint. No repeated upstream method
credit. Original C/A/root exact immutable remote F ZIP SHA
8e84934a3c7979433acb253053032517a6b3a88770ff1da81e4540801031a445,
unchanged embedded only; own helper fixed exact pins. Claim #1
8269547025, #111 parent f0c8f841c36a49d4805ddc791c827bcdd258c68a,
main754a21b10828fc7c64cb1adfe1b3ad17058b467f.

From own extracted directory: `python3 -I -B make_witness.py < produce.json`
and `python3 -I -B verify_witness.py < verify.json`;
`python3 -B -m unittest -v test_membership`.
