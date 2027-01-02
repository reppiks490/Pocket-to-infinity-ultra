# L05-V4-H — detached selected payload overlap accounting

A fixed offline synthetic same-window consumer of two actual L05-G
detached selected-payload verification requests and exact receipts. C
and F require actual complete supplied-byte chain custody; G verifies
one caller-pinned metadata skeleton and selected payload bytes only.
H compares two independently verified G disclosures of that same exact
window, tracking duplicate copies, overlap and complementary coverage
without a new chain witness, inferred identity, trust chain or hidden
payload recovery. This is not authentication, actual history or privacy
verification. Metadata and low-entropy digests remain potentially
sensitive; fixtures are synthetic non-sensitive, no private data.

Exact request {left,right,expected_anchor,expected_tip}, each side
exact {verification_request,verification_stdout_sha256}. Full original
G detached verification request including caller expected witness digest,
anchor/tip, explicit selection and provided canonical base64 bytes.
Each side receipt is SHA256 of actual G canonical stdout INCLUDING LF.
Outer explicit anchor and tip objects same original sequence and digest
format, exactly match both side caller pins. Same literal entity, exact
canonical original metadata frame entries and same window required.
Independently valid alternate suffix with different tip/anchor/window
refuses instead of combining. Different G witness selection digests
are normal; underlying C stdout digest labels may differ even when
frame skeleton agrees (e.g. different supplied custody segmentation).
Report only equality flag for labels; underlying C is not executed or
verified in H. No source truth or compatibility inferred from labels.

Two literal reviewed source files (original G verifier/core) preflight
length and exact SHA before activation, same checked buffers staged
in fresh private temporary directory, fixed actual G CLI -I -B with
minimal environment and timeout. Canonical exact stdout and expected
side digest checked. Independently re-frame every entry with original
binary domain/count/length/digests from supplied skeleton, verify
contiguous unique revision IDs, exact anchor/tip and actual G report
counts, re-decode and hash every selected supplied byte array using
canonical strict Base64. Compare overlap bytes directly (not hash-only),
never treat equal payload at distinct coordinates as overlap. Compare
exact canonical entry skeleton across sides (metadata only; hidden
bytes are not read, recovered or verified).

Output only anonymous four disjoint coordinate/declared-byte counts:
both, left-only, right-only, neither; separate left/right verified
counts/bytes, union verified counts/bytes, duplicate selected copy
counts/bytes and hidden unverified count/declared bytes. Exact
conservation of union and duplicate copies; a hidden empty payload
still counts as unverified coordinate. Full disclosed-coordinate flag
describes only supplied exact window, not actual source completeness.
No caller hashes or raw IDs, coordinates, labels, payload/base64 or
new proof/witness emitted. No output selecting a preferred disclosure,
no provider, dispatch, actual transfer or external action.

Falsifier: same 4-coordinate skeleton, equal two selected per side.
{1,2}/{1,2} union2 hidden2 and intersection2; {1,2}/{3,4} union4 hidden0
intersection0. Same bytes at sequences1 and2 do not collapse identity.
Partial overlap with empty payload, distinct C receipt labels and
alternate same-anchor tip rejection. 9 new methods incl16 independent
seeded original-framing and set/byte accounting controls, actual2048
coordinates near max safe integer and union128 selected, 2MiB exact
overlap duplicate copy bytes, stale receipt/metadata/selection/typed
and base64 failure, malformed/wire cap, exact fixture stdout and valid cross-side receipt pin refusal, and two benign dependency marker controls using identical valid pair input before mutation, after mutation and after pristine restoration.
Two exact CLI fixtures. Preregistered PLAN and red missing new
entrypoint before implementation. No old tests counted again.

Bounds: original G verifier 8MiB raw/canonical each, witness4MiB,
2048 coordinates,64 selected each,64KiB/2MiB declared payload; H
16MiB raw/canonical total,1MiB output incl LF, max128 union selected,
≤4MiB decoded copy bytes, strict UTF8 duplicate keys, numeric metadata
only original safe integers, negative-zero refused. Fixed timeout30s
per verifier; sanitized exit2/no stdout on malformed/pin/incompatible
input. Trusted interpreter, stdlib, OS; not hostile runtime sandbox.
Original exact G source ZIP SHA
6c8b68c07c04baf7c1e3aae0471b2239f17ede12d2681fc62eef7805b7dc6748,
exact immutable #111 db6f2e9b55997616e1f896356043c3e402dcf157,
main8eccbf8accd75897d6ab3f2a793e264984e1e885. Original dependencies
embedded unchanged ZIP only; no GitHub claim/write until root review.
No merge/deploy/native/registry/host/source truth or activation.

Run `python3 -I -B selection_overlap.py < repeated.json` or disjoint.json;
`python3 -B -m unittest -v test_overlap`.
