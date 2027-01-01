# L05-V4-I — detached physical-line / revision-payload selected binding
Fixed offline synthetic handoff between L16-D's selective raw physical line
proof and L05-G's detached anchored revision metadata witness. L05-E requires
complete C supplied-byte custody; this only supplies nominated payload bytes.
Does not invoke C chain custody, D prove, L16-H seam audit, or H overlap.
No inference of physical/revision identity, authenticity, source truth,
actual history, external trust, hidden bytes, missing-byte recovery or privacy.
Digests and metadata can reveal guessable content; synthetic/non-sensitive only.

Request exactly {physical_request,chain_request,physical_stdout_sha256,
chain_stdout_sha256,expected_root,expected_anchor,expected_tip,mapping}.
The first is the unchanged original D verify-only request including caller root,
proof and selected physical line bytes; second unchanged G detached verify
request with caller witness digest, anchor and tip, selected sequences and
canonical Base64 payloads. Exact receipt pins are SHA256 of actual canonical
ASCII compact sorted JSON stdout INCLUDING LF. Outer caller root and anchor/tip
must equal original pins. No claim caller pins are authoritative. Literal
seven executable dependencies all checked size/SHA before any activation;
same verified buffers privately staged, actual fixed D verify and G verifier
with -I -B, minimal env, 30-second timeout each; D validates original physical
commitment and classifies only disclosed lines, G recomputes original metadata
framing and selected bytes. C custody receipt label is NOT recomputed; D
whole-source root is NOT reconstructed from all physical bytes. No arbitrary
code path, no hidden payload, source lookup or external action.

Mapping contains 1..64 exact {line,sequence}, explicit one-to-one and onto both
verified selections, order immaterial. Compare exact raw bytes directly,
recheck decoded selected byte lengths/hashes and conservation against actual
receipts, distinguish CRLF/LF and final unterminated bytes. Accepted and
rejected physical bytes may both bind; classification is not authenticity.
Identical bytes in different valid coordinates can satisfy a different caller
mapping: membership and equality do not prove intended correspondence.
No echo of ordinal, sequence, root or entry digest, raw data or identifiers.
Only anonymous counts, bound bytes, accepted/rejected counts, unselected physical
line count and hidden revision count, fixed limitations. A zero hidden count
does not establish actual source completeness. No general transport integration.

Bounds: strict UTF8 JSON duplicate keys, decimal/exponent/nonfinite and -0
metadata refused, safe integers; 24MiB+4096 raw/canonical total and original
16MiB D/8MiB G canonical envelopes, 64KiB max selected line/payload to satisfy
G, 2048 declared chain entries, 2MiB selected chain payload incl declared hidden
budget, original D 10000 physical lines and 2MiB source commitment; output 4096
bytes, sanitized exit2 no stdout on refusal. D alone can verify overlong line
which G cannot bind; this limitation is intentional. Trusted runtime/OS.

Independent original frame test fixture constructs same synthetic 4 selected
payloads as original D selected proof, chain fifth hidden declared bytes only.
Actual G/D separately produce caller pins and own actual CLI verifies 4
coordinates/21 bytes, 3 accepted, 1 rejected, 2 physical unselected, 1 hidden.
Counterexample: actual independently valid G for same parsed JSON with
different CRLF/LF versus valid D must refuse; swapping two real selected
coordinates with these unequal raw bytes also refuses. Full chain selection
second exact fixture still has physical unselected 2. Wrong/missing/duplicate
mapping, bool ID, stale receipt/root/tip and altered selected raw payload,
duplicate lexical keys, two valid-input dependency tamper controls restored
to pristine, 8 new actual methods; no repeat credit of upstream tests.
Preregistered PLAN and missing entrypoint red, then actual root-path correction.

Source ancestry exact #111 89005c783c5df67f0b53688016d2de5e3e755e60,
#83 fe58db2f46d598350ce31f0868df18beec77929b, observed main
4b675a95af455ea347fd87db9b169e8325baa289, #244 97846842b561c2443380a63720b2841e9f189dfb.
Original remote ZIP G6c8b68c07c04baf7c1e3aae0471b2239f17ede12d2681fc62eef7805b7dc6748
and D c1d10890c3932cf2973724850f8e03e181027f533e106d28d24a02e61c04565f.
Seven unchanged source dependencies separately compared exact immutable Git blobs;
archive-only closure, no loose original dependency edits. Synthetic-physical.json
is exact original D selected fixture, test-only, no extra original methods.
Local only pending root review; no merge/deploy/native/registry/source admission.

From extracted root:
  P=portable_lattice/l05/detached-physical-binding
  sha256sum -c "$P/SHA256SUMS"
  python3 -B "$P/test_binding.py" -v
  for n in partial full-chain; do python3 -I -B "$P/detached_binding.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"; done
