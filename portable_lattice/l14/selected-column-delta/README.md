# L14-V3-F — selected-column diagnostic delta, not a projection proof

Fixed offline synthetic consumer of actual L14-V3-E explicit selected-row
cross-root comparison. E compares full selected rows; F compares a caller
explicit ordered subset of existing verified original columns and aggregate
complement. All **full selected token rows and headers** must be supplied
and verified as before; no concealed column, hidden row or missing value
reconstructed. No new Merkle root, new membership proof, independently
verifiable projected proof, evidence that hidden columns are equal, inferred
row match, privacy/authenticity guarantee, spreadsheet activation or file
modification. Complement is only originally supplied and verified selected
row columns, not any hidden data.

Input exactly {comparison,comparison_sha256,columns}. comparison original E
request with two distinct caller-pinned roots, actual B proof payload and
full correct B receipt pins on both sides, explicit complete selected
index bijection. comparison_sha256 full actual E canonical ASCII JSON SHA
(sorted keys, compact, no LF). Recompute actual E and actual B verify both
full selected-token proofs again; root/header/receipt/absolute ordinal
bindings all preserved. columns array 1..64, ordered distinct objects
{index,header_token_sha256}, exact original zero-based column index,
SHA256 of original header inert token as canonical JSON string. Verify
original header token matches pin and decoded kind is string; no implicit
column matching/reordering. Order is explicit and binds projection digest.
Two roots retain exact same full original header per E.

For each explicit E row pair independently compare exact inert tokens and
typed kind. Token equality authoritative (bool/int/real/string distinct,
signed zero, null vs empty text). Separate projected counts and complementary
original selected-row column counts sum per pair to E full cell counts;
aggregate full typed changes match E actual transition table; projected
column exact counts and type changes per column. Four row classes:
neither, projection-only, complement-only, both changed. Projection equality
computed by exact selected token equality not digest, complement equality
similarly; zero complement columns is vacuously equal. No equality claim
for unselected rows. Full E row/content digest and count binding rechecked.

Projection hashes are diagnostic non-Merkle hashes over canonical ASCII
sorted compact JSON (no LF), distinct explicit domain strings:
- projection_spec_sha256 = digest {domain:"L14-V3-F-projection-spec-v1",
  header_sha256,columns: ordered caller exact index/header-token digest list}
- side projected_content_sha256 = digest
  {domain:"L14-V3-F-projected-content-v1",projection_spec_sha256,tokens:
   selected row tokens in nominated order}. Content-only, equality not
  record identity or proof. No raw tokens returned.
- each pair context includes actual two root SHA, two B receipt SHA,
  absolute left/right indices and projection_spec_sha256.
- projected_cell_change_sha256 = digest
  {domain:"L14-V3-F-projected-cell-change-v1",context,changes:
    only changed projected cells in nominated column order, each original
    index, left/right kind and canonical token-string SHA}. Digest only,
    no raw token or individual cell token hashes output.
- projected_content_context_sha256 = digest
  {domain:"L14-V3-F-projected-content-context-v1",context,
   left_content_sha256,right_content_sha256}.
No new Merkle root or proof; hashes alone do not independently verify a
projection. Context hash not authenticated data. Hashes, ordinals and counts
may disclose information; synthetic fixtures only.

Falsifier: two E pairs each one same-type changed cell (full E unchanged2,
changed1), one change in complement only, one projection only. Projection
diagnostics distinguish them without any claim of hidden columns.
Typed fixture signed real zero, bool/int and null/empty text; order affects
projection digest, exact typed transitions conserved. Explicit all-column
projection complement empty. Full-selected-equal-hidden-different case
remains limited to selected rows.

Inherited E/B/A/inert limits 128 selected pairs/64 columns/1000 original
rows, max16 ranges/320 siblings. Raw/canonical wire and output ≤1MiB inclusive
(output LF incl), malformed/duplicate JSON/UTF8, wrong receipt/header/column/
same root/pair/limit refusal sanitized stderr exit2 no stdout. Four literal
reviewed dependency source SHA/length preflight before activating held E
bytes, E/B/A independently recheck fixed nested sources before compilation,
no caller-selected code/path, arbitrary dispatch, install or network.
Trusted interpreter/stdlib/OS not sandbox for malicious environment/concurrent
tamper. Minimal source ZIP four exact runtime deps plus only own files.

11 new methods, 30 independent seeded original typed-value projections,
exact independent canonical projection/content/change digest oracle,
64 cols×128 pairs boundary, full/partial projection, hidden differences,
four row classes/type changes, order, malformed, four benign preactivation
marker refusals. 2 fixed actual CLI fixtures; actual E/B/A/inert inside
tests, no repeated upstream methods credited. Test-first missing module red.
Claim #1 8257563328, #141 exact parent 2da9cabf513cfdfb58e3bdb6031e2a3eaef54fee.

Replay:
```sh
sha256sum -c portable_lattice/l14/selected-column-delta/SHA256SUMS
python -B portable_lattice/l14/selected-column-delta/test_projection.py
for x in split typed; do
 python -I -B portable_lattice/l14/selected-column-delta/projection.py < "portable_lattice/l14/selected-column-delta/example.$x.json" | cmp - "portable_lattice/l14/selected-column-delta/example.$x.expected.json"
done
```
