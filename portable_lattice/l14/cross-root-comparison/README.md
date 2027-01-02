# L14-V3-E · Exact selective cross-root row comparison

Earlier A/B verify membership at one pinned inert-table root; C/D derive
same-root union, intersection and left-minus-right. This companion compares
only explicitly paired selected token rows verified under **two different**
caller-pinned roots. Absolute positions are deliberately supplied by the
caller, not inferred from equality, keys, ordering or record identity.
No full-table or hidden-row input, recovery, disclosure, source authenticity,
privacy guarantee or spreadsheet activation.

From a fresh source ZIP extraction root (Python standard library):

    P=portable_lattice/l14/cross-root-comparison
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/cross_root_comparison.py" < "$P/example.json"
    python3 -I -B "$P/cross_root_comparison.py" < "$P/example.equal-selection.json"
    python3 -I -B "$P/cross_root_comparison.py" < "$P/example.typed.json"
    python3 -B "$P/test_cross_root.py"

Request exactly {left,right,pairs}, each side exactly
{request,receipt_sha256}; request exactly the B verify payload
{proof,expected_root,header_tokens,selected_rows} without operation
wrapper. receipt_sha256 is SHA-256 of actual canonical complete B verify
report excluding its final newline. Canonical JSON ASCII-escaped UTF-8,
sorted object keys, compact separators, finite scalars, no Unicode
normalization. Root digests must differ and actual verified header token
arrays and header digests must be exactly equal. Pairs is an array of
objects exactly {left_index,right_index}, zero-based absolute ordinal
in each original committed table, preserving supplied pair order.
Requires a complete explicit one-to-one bijection of the two selected
sets (1–128 pairs); duplicate, missing, extra or hidden indices, empty
or unequal selected sets and unpaired rows refuse the whole result.
There is no implicit pairing or automatic row alignment. Original
different-root tables may have different row counts.

Three literal exact reviewed dependency files (B/A/inert) preflighted by
length and SHA before activating exact checked B bytes. B/A nested
loaders independently recheck fixed dependencies before compiling exact
checked bytes. No caller-selected paths/imports, cached bytecode or
arbitrary dispatch. Source integrity pinning is not an OS sandbox.
Actual B verifies each full membership proof against its own explicit
root before comparison. Independent association of supplied selected
row tokens to canonical proof ranges yields absolute ordinal maps. New
comparison independently validates scalar token base64/canonical JSON
round-trip and scalar type classification after actual B. Exact token
equality is authoritative for cell equality; signed real zero, boolean,
integer, real, text and null remain distinct, and null is not empty
text. No decoded values are emitted or used for record linkage.

Report includes exact input/pair/receipt/root/header digests and original
row/column counts, equal/changed paired rows and unchanged,
same-type-changed, type-changed cells, sparse changed-cell type count
table (same-kind and cross-kind entries). Cell counts sum to paired rows
times verified columns; changed transition counts sum to changed cells.
For each caller pair output indices, equality, three cell counts and
SHA-256 of canonical complete inert token array per side (no token
payload). These are content-only row hashes, independent of root or
ordinal, explicitly NOT Merkle leaf digests. Equal content hashes at
different roots/positions do not prove same record identity;
no proof for unselected row membership, absence or changes, no full
table equality claim even if all selected rows compare equal. Hashes,
ordinals and counts may reveal information: synthetic/public-safe only.

Caps: 1MiB complete wire and output, 1–128 complete pairs, inherited
1000 original rows per table, 64 columns, 16 canonical disjoint proof
ranges and 320 sibling nodes, original text/scalar/transport bounds.
Duplicate JSON keys, malformed or tampered proof/root/token/header,
stale receipt, incomplete/ambiguous pairing, source mismatch and
over-cap requests refuse entire result (exit2 sanitized stderr, empty
stdout). No partial report. No spreadsheet/file operations.

Synthetic falsifier: first root selected (ordinal0, ordinal1), second
root selected (ordinal2, ordinal0) paired in caller-specified order.
An equal selected row moves to a different position, retains its
content hash despite distinct roots, while the other paired row changes
-0.0→0.0 (same type) and null→empty text (type change). Separate
equal-selection fixture with hidden differences demonstrates no whole
table equality; typed fixture bool/int/real/text/null and signed zero.
Tests use independent original-value typed tuple/float.hex comparison
and actual B.prove and B.verify via isolated CLI, 20 seeded controls,
duplicate values and explicit ordinal permutation, 128-pair/1000-row
boundary, 129 refusal, stale/tampered proof and receipt, same root,
different valid header, bad pair and dependency guards. No original
source mutation, registry/native/host activation, merge/deployment.
Original dependencies embedded ZIP only, no loose edits.

Claim #1 8256976303, #141 parent 88e658db711ab405bf73fe089982f121866cac6e,
observed main 4621cbe6a8ea23f735aaae3d8e8162be40285c66.
