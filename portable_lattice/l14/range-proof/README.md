# L14-V3-A — exact inert-table contiguous range membership

Fixed offline synthetic source utility. Unlike L14-B ordered chunk recovery,
this creates a SHA-256 commitment over the exact row-token bytes of an already
fully validated original L14 inert bundle, then proves one contiguous
half-open row range without including any other row tokens. No spreadsheet
opening/activation, formula execution, provider or raw production data access.

Three fixed JSON CLI operations:
- `{"operation":"commit","bundle":{"transport":"...","manifest":{...}}}`
- `{"operation":"prove","bundle":{...},"start":1,"end":3}`
- `{"operation":"verify","proof":{...},"expected_root":"<independently pinned sha256>","header_tokens":["L14_..."],"selected_rows":[["L14_..."]]}`

Bundle is exact original L14 encode output. Commitment and proof demand
complete original pinned decode validation (transport hash, shape,
canonical token bytes, decoded typed table hash, independent re-encode).
Every row and header token remains exact ASCII token spelling; LF and comma
separator bytes are included. Verify receives only caller-supplied header
tokens and selected row token lists; canonical syntax, types and shape
revalidated, and explicit independent caller root required. It cannot check
hidden row content, original full manifest, or source provenance. Proof
outputs only root/header hashes, count, columns, 0-based absolute range,
and canonical sibling coordinates/hashes. No default raw token output;
verify returns success metadata only. Header and selected tokens are
caller-supplied sensitive data (L14 base64url is reversible, not encryption).
Hash-only hidden sibling digests may permit guessing low-entropy content;
not a zero-knowledge or confidentiality proof. Commitment integrity
relative to a caller-pinned root, not authenticity/signature, no inferred
identity, completeness or truth. A self-supplied forged root is not trust.
No network, external dispatch, registry, native/device/browser/deploy claims.

## Exact tree grammar

All hashes SHA-256 of prefix `L14-RANGE-v1\0`, tag ASCII followed by NUL,
then the listed binary fields. U(x) is unsigned 64-bit big-endian;
F(b) = U(length in bytes) || b. Header line token bytes include trailing LF,
row line includes LF. Let H be the header digest; N row count, C column count.
- header: U(C) || F(header line)
- leaf: H || U(N) || U(absolute zero-based row index) || F(row line)
- pair: U(parent level) || U(parent index) || left digest || right digest
- odd: U(parent level) || U(parent index) || left digest
- empty: H || U(0)
- root: H || U(N) || U(C) || sole tree digest (or empty digest)

Leaf level 0, each parent level increases by one; index is floor(child/2).
Each odd last child is explicitly single-child hashed, not duplicated.
Tree root includes count/header/width even for empty. Identical row bytes
at different absolute positions have different leaves. Typed original L14
tokens preserve null/empty, bool/int/real, signed real zero, huge integers
up to original 1024 bits, leading zeros and literal formula-looking text.
No token decoding is emitted.

For contiguous membership [start,end) within nonempty N, require
0<=start<end<=N. Empty interval refused for a nonempty table (no membership
claim). Empty table permits only [0,0], verifying empty commitment, not
row presence. Full selection has no sibling hashes. The frontier includes
only missing sibling subtrees adjacent to known paths; levels and indices
strictly canonical sorted unique, exactly required nodes, no extras or
omissions. Reconstruct each level, explicit odd rule, compare wrapper root.
Altered hash/root/header/count/index/row order/duplicate proof invalid.
Hash collision resistance assumed; not a proof against a compromised
runtime or source.

Limits inherited from L14: 1000 rows, 64 columns, 2048 UTF-8 bytes per
text, max 1024-bit integer, 2 MiB decoded table, 4 MiB transport, 5 MiB
raw CLI / canonical supplied API input; proof at most 64 sibling records.
Strict JSON, duplicate keys/invalid UTF-8/nonfinite and original 312-token
numeric caps. Verify bounds header+selected token byte totals and supplied
proof; no extrapolation, raw input echo or partial results on refusal.

Pinned original source: literal sibling inert_table.py read at most 6390
bytes, exact size/SHA checked before compiling same reviewed bytes.
No sys.path module resolution or pyc. Entry calls recheck disk; authored
harmless marker in disposable mismatched dependency does not execute.
No unknown code loaded. Exact #141 parent d2e7e0cabd610b822bce8df83020ff1cd03428c6,
Git blob ec16d060cfd33ae388249123348f5fa673381732, SHA256
fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a,
remote source ZIP b6ba1544fdc634415563065730b8c60bad85b40fe524ed32307da34a1f9913b0.
Observed main 2e89624e4866a340f5280d220dfc602ffef7d58e,
claim #1 comment 8253422582. Original source/tests/fixtures unchanged in
standalone archive only; new loose publication scope
portable_lattice/l14/range-proof/.

From extracted root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/range-proof/test_range_proof.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l14/test_inert_table.py
python3 -B portable_lattice/l14/range-proof/range_proof.py < portable_lattice/l14/range-proof/example.commit.json
python3 -B portable_lattice/l14/range-proof/range_proof.py < portable_lattice/l14/range-proof/example.prove.json
python3 -B portable_lattice/l14/range-proof/range_proof.py < portable_lattice/l14/range-proof/example.verify.json
```
Fixture N=5, [1,3), two duplicate typed rows at distinct indices and three
sibling digests, exact root c9a6991de83c598ffcd856baf9ab56f7baae8c1f91515246818157ecc8434da0.
All fixtures synthetic only. API commit(bundle), prove(bundle,start,end),
verify(proof,expected_root,header_tokens,selected_rows).
