# L16-V3-D — exact raw physical-line membership proof

Fixed offline synthetic raw-line custody commitment and selective
membership proof. Unlike L14 typed inert table, range or union proofs
(and A3 diagnostic accepted-row table), this commits exact original
physical LF-delimited bytes including CRLF, invalid UTF8/blank/other
quarantined lines, duplicate raw lines at distinct physical positions,
and nonempty final unterminated line. Actual L16-V3-C multi-seam
checkpoint consensus qualifies the complete supplied source before
proof generation. Verification can use only chosen disclosed physical
line bytes and proof, not unselected source data. No external authenticity,
missing-byte recovery, complete-source proof from selective disclosure,
privacy-preserving hash claim, repair, registry/native or deployment.

## Fixed API/CLI

prove request exact object {operation:"prove",consensus_request,
consensus_receipt_sha256,expected_root,selected_ordinals}.
consensus_request is exact original C with full supplied canonical
base64 source, source_sha256, 1..4 exact B resume requests/receipt hashes
for distinct seams; consensus receipt pin is SHA256 original compact
sorted ASCII JSON without LF. Actual C verifies complete exact same
source and every seam; exact pin mandatory. D independently decodes
supplied bytes, re-runs original MONOLITHIC.quarantine on whole source
and directly scans physical LF boundaries, byte offset/length/hash and
complete root classifications/reasons; must match C entire line_inventory
and inventory SHA, counts/source bytes. No partial/false count table.

Caller supplies expected_root (explicit lowercase hex64), which must
match locally generated exact root; caller can recompute a different
self-consistent source/root, so no external authority inferred. Ordinals
1-based physical line positions 1..n, unique integers, 1..64 selected
on nonempty source; input order immaterial. Empty source requires empty
selection, special empty commitment. No empty selection allowed on
nonempty source. Proof contains header/source SHA, total bytes, line
counts accepted/rejected, root SHA, selected ordered physical metadata
(line,offset,length,sha256,status,terminated_by_lf, reason iff rejected)
and exact sorted minimal sibling frontier coordinates/digests. No raw
source/base64 or decoded data emitted. Consensus receipt pin separate
from content-root grammar; same verified bytes and classifications
commit identically regardless of submitted checkpoint seam locations.

verify request exact object {operation:"verify",expected_root,proof,
selected_raw_lines}. The only raw bytes supplied here are selected
objects {line,base64}, one per proof selected line in same ascending
ordinal order. Verify canonical proof/type/shape, counts, selected exact
physical line nonempty and no internal LF, LF flag matches, only final
line may omit LF, lengths/offset/ordinal bounds, selected adjacent
offset continuity (gap/overlap checks and boundary first offset0/last
end=length). Check decoded raw bytes SHA and independently invoke actual
original root quarantine per disclosed line, require one physical line
and exact accepted/rejected status and reason. Reconstruct exact
canonical minimal frontier from selected metadata and hashes only,
no hidden bytes, require caller expected_root. No proof generation or
C.audit in verification operation, original root loaded through exact
reviewed C closure but only selected line classification invoked.
Outputs verified root/proof hashes and selected count/bytes/class counts,
whole_source_verified=false even if selection happens to be exhaustive:
selective verifier does not reassemble source SHA from hidden/source
bytes or certify omitted classifications or external authenticity.
Source SHA, total bytes, counts and other metadata are committed
claims under root, not independently known externally. Digest/metadata
could reveal guessable source content; synthetic/non-sensitive only.

## Exact binary commitment grammar

H(tag, parts...) = SHA256(ASCII "L16-PHYSICAL-LINE-v1" followed by NUL,
tag ASCII followed by NUL, then concatenated parts). U(x) unsigned
64-bit big-endian; frame(b)=U(length(b))+b. All hash operands raw
32-byte SHA digests, not hex text. Each leaf:
H("line", U(1-based ordinal), U(zero-based byte offset), U(byte length),
line_SHA256, ASCII "A" accepted / "R" rejected, frame(UTF8 reason or
empty for accepted), single flag 0x01 LF terminated or 0x00 otherwise).
Leaves ordered by physical ordinal, level0 zero-based indices. Internal
paired H("pair", U(parent_level), U(parent_index), left,right);
unpaired final child H("odd", U(parent_level), U(parent_index), left).
Never duplicate odd leaf. Empty tree H("empty") with no other operand.
Root H("root", raw source_SHA256, U(total_bytes), U(line_count),
U(accepted_count), U(rejected_count), tree_hash).
Frontier for selected indices: for every touched parent at every level,
include in-range unused sibling not in current known index set, ascend
to known parent set; coordinates lex ordered (level,index), exact no
extra/duplicate/omission/reorder. Verification reconstructs only selected
paths; all proof shape and roots exact. Hashes aren't signatures and
the provided pin must come from a trusted context for authenticity.

Example source six physical lines: CRLF accepted, invalid UTF8 reject,
blank reject, two equal accepted LF physical lines, final unterminated
accepted. Actual C two seam consensuses; selected ordinals1,2,4,6
(accepted3/rejected1), exact physical root
e807eccdd7f6b0afc7fff5b1b1d8288bf7d600094e6968024eb8e3addd5d11b3,
proof SHA5ff3ec6a383b62ce373c0af3c0cf9a66785151d257432c62b2fe4a788ce81b17.
Both prove and separate selected-only verify produce no raw-line payload.
Same parsed JSON CRLF versus LF yields different root; blank vs invalid
UTF8 reason distinct; identical raw bytes duplicated at different
ordinals cannot be substituted; odd/empty trees separately verified.

Bounds inherited C source ≤2MiB and 10000 physical lines,1..4 seams,
≤1024 chunks per seam, exact original line/record lexical limits and
rejection precedence. D ≤64 selected, ≤896 boundary siblings, aggregate
selected bytes≤2MiB, outer strict UTF8 duplicate keys and integer
metadata parser, ≤16MiB raw wire, ≤1MiB output including LF. Original C
nested canonical and output bounds apply. Exact source gate and
shape/digest/proof/cap mismatches refuse fixed sanitized stderr exit2,
no partial stdout. Only literal fixed prove/verify operations
(no generic code or source dispatch). No inference/recovery/persistence
or full-repo suite.

Exact C #83 parent 9da672b51ead893085969a93b1b3669aa9cf6c41 original
remote ZIP SHA eb71c98b0453719a91c57b28d8a672686dd64019addb33e3bab81d21becb90af
blob205a133c638034608d1c61954c4e9ed0b89df3d8, verified immutable remote
extract. C checkpoint_consensus.py 11117B SHA
1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7 blob
efbe5eaff23eca6d482decd2cdb644f3dab610fe; B stream_resume.py 9453B SHA
88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0;
A stream_quarantine.py 6403B SHA
9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d;
original quarantine.py 4694B SHA
7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0.
All four literal exact source length/hash checks before C actual
same-byte buffer activation; C/B/A existing fixed reviewed loaders
recheck literal dependencies. No input-selected code path or package
cache. Trusted entrypoint/interpreter/stdlib/OS required; not sandboxing.
Unchanged dependencies ZIP only, no loose overwrite.

Eight actual methods, 25 independent seeded raw/physical/Merkle and
frontier coord/hash oracles with actual C consensus and actual selective
membership; exact proof/verify fixture pair, duplicate equal raw
bytes positions, CRLF/LF, reject reason, odd/empty, overlong65537B
selected rejected line, tamper/root/ordinal/offset/reason/omitted/extra/
reordered sibling, wrong selected raw bytes, actual 64/65 selected,
10000/10001 physical lines,16MiB/+1 raw wire and four benign marker
tamper refusals. Representative red before CLI existed (path strings
sanitized only). No repeated upstream test credit. Fresh ZIP:

    sha256sum -c SHA256SUMS
    P=portable_lattice/l16/physical-line-proof
    for n in prove verify; do python3 -I -B "$P/physical_proof.py" < "$P/example.$n.json" | cmp - "$P/example.$n.expected.json"; done
    (cd "$P" && python3 -B -m unittest -v test_proof.py)

Claim #1 8256211723 observed main
f1d692ea10d178f5df0147cc16c4be01444e7291. No main/host integration,
native/registry, deployment or source authenticity.
