# L14-V3-G — single-parent selected proof partition

Fixed synthetic offline proof-only consumer of one actual L14-V3-B
verified membership, preserving original A Merkle root and inert token
grammar. A/B prove requires whole original bundle, C/D require two
parent proofs for set operations; here one already verified parent can
be partitioned into explicit disjoint group memberships without any
second proof, whole table, hidden row retrieval, spreadsheet execution,
recipient communication or actual sharing. Not anonymization,
confidentiality/zero-knowledge, provenance, source truth or authenticity.

Exact request {parent_request,parent_receipt_sha256,groups,residual_ranges}.
parent_request exact B verify payload {proof,expected_root,header_tokens,
selected_rows}; actual B verifies caller-pinned root and every supplied
selected row/header token. parent_receipt_sha256 is SHA256 of actual B
canonical ASCII-escaped compact sorted report without LF. Root is
caller-pinned, not independently authenticated by this tool. 1..8
groups exact {group_id,ranges}, unique nonblank literal synthetic label
<=128 UTF8 bytes, no ASCII control characters; result includes only
group ordinal and canonical label digest, no label/token echo. Each
group explicit canonical sorted/coalesced nonempty original zero-based
half-open ranges, at most16. Adjacent ranges within same group must be
coalesced; adjacency across groups allowed. Groups disjoint and subset
of already verified parent ordinals. residual_ranges explicit canonical
ranges (may be empty), also disjoint and jointly with all groups exactly
equal parent membership; omitted, duplicate, hidden or unclassified
index refuses. Residual is only designated withheld selected indices,
not hidden source data or deletion; no residual proof output. No
nonempty membership for genuinely empty table, so this partition
consumer refuses empty parent (empty commitments remain B's job).

Independently reconstruct original A domain-separated binary tree
from exact verified selected token bytes and actual parent sibling
digests; header, leaf with original count/absolute index, pair or odd
node with level/index, wrapper root. Top-down traversal finds maximal
hidden sibling regions independently of B's bottom-up traversal.
Never guess a node beneath a hidden sibling. Derive each group canonical
frontier using only already reconstructed known hashes (previously
selected unassigned rows can be represented by checked hashes);
actual B.verify every derived proof against same root and exact group
selected tokens supplied internally. Independently reconstruct each
derived root again. Also derive and verify covered union proof using
same verified parent nodes, not full-table prover or C. If residual
empty, require covered union proof and actual B receipt byte-identical
to original parent; otherwise union includes only explicit nominated
groups. Exact group+residual conservation and separately original
hidden row count. No raw header/selected/hidden token or decoded scalar
emitted. Content equality cannot replace original absolute row index;
duplicate rows at distinct positions remain distinct. No new Merkle
grammar or projection proof. Hashes/ordinals can disclose low-entropy
metadata, synthetic/public-safe only.

Falsifier original five equal typed rows, parent indices0,2,4.
Explicit groups0 and4 each verify separate absolute membership, index2
residual withheld, original1/3 hidden. Group proofs cannot be exchanged
merely because rows have equal token bytes. Full partition four rows,
two explicit groups and no residual yields exact original parent
proof/receipt. Hidden/overlapping/unclassified selection refused.

Caps inherited B/A/inert: original 1000 rows/64 columns, canonical
token bounds,16 ranges/320 siblings per input/output proof. G 1MiB
raw/canonical input, 1MiB report including LF, ≤8 nonempty groups.
Union may exceed16 ranges even if each group valid; refuse rather
than relax original B. Strict UTF8/duplicate JSON keys and original
numeric bounds; sanitized stderr exit2/no partial stdout. Three
literal exact source byte size/SHA preflight before compiling held B
bytes, B/A reverify fixed nested dependencies. Trusted interpreter,
stdlib/OS required; not hostile runtime sandbox. No arbitrary code
selection, provider/network, registry/native/host activation/install,
deployment or merge.

Eight new methods incl14 independent seeded original full-tree oracle
and exact B.prove comparison of each output group/union test-only,
actual1000-row/eight-group boundary, derived 17-range union refusal,
1MiB wire/+1, empty parent, hidden/overlap/missing/typed index/receipt/
root-token refusal and benign dependency marker. Two exact CLI
fixtures. Test-first exact fixture correction (root encode envelope),
then red missing entrypoint. No repeated original tests counted.

Run `python3 -I -B proof_partition.py < partial.json` or full.json;
`python3 -B -m unittest -v test_partition`.
Exact immutable original B source ZIP c6d160f7199a41242a5db1ed580d75841461cd548e556ce833a76e8789d7082b;
original source unchanged embedded only. Claim #1 8269701989;
#141 exact parent e221e047f2bf815d8e6213ffb4441cc78afc7d62;
main754a21b10828fc7c64cb1adfe1b3ad17058b467f.
