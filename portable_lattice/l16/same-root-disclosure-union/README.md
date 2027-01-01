# L16-V3-G — same-root synthetic disclosure union

Multiple independently supplied exact D verify-only / E byte-cover receipts
on one explicit caller-pinned physical root and one absolute target range.
This fixed offline synthetic consumer takes 1–4 disclosures, each with
the identical explicit target, and actual source-bound E receipt digest.
It does not generate a new proof, call C full-source consensus or D.prove,
invent missing bytes, retrieve actual archives, establish authenticity,
alter any source, or emit raw source/slice bytes, line IDs or base64.

Input exact {expected_root,target,disclosures}; target is the original E
explicit {range_id,start_offset,end_offset_exclusive}. Each disclosure is
{cover_request,cover_receipt_sha256}, exact original E request and SHA256
of canonical sorted compact ASCII receipt without LF; exactly one range,
identical name and absolute half-open byte bounds in each. Every pinned
root, header source SHA, byte count and line count object must agree. Actual
F.qualify fixed **one-side** helper invokes E.audit (actual D.verify)
and independently verifies exact selected byte length/hash, LF flags,
offset/fragment geometry, each E receipt and all disclosed runs, no
cross-root F comparison. F proof/source identity limitations preserved.

Reconstruct only provided verified slices. Overlay bounded cut endpoints;
each elementary interval counts number of covering disclosures
(duplicates count as additional observations, not additional unique bytes).
Explicit equality across all overlapping provided bytes mandatory. Positive
coverage intervals merge into exact contiguous covered runs with incremental
SHA256 over actual supplied bytes once; gaps stay explicit with no hash.
Histogram index k gives bytes disclosed exactly k times (including 0).
Duplicate disclosed bytes equals total receipt-covered bytes minus union
covered bytes, not count of repeated physical records. Verify both weighted
and unique conservation. Absolute byte coordinates not Unicode character,
record or document units. No inferred alignment or semantic equality.
Complete target SHA only if every offset in one explicit target is
provided and verified; full-source header hash compared and mismatch
refused only if that target is exactly [0,total) and complete. Empty source
explicit [0,0) yields empty hash only. Partial matching overlap cannot
infer hidden equality, recovery, privacy, completeness outside target,
or source authority. Hashes/positions may be guessable; synthetic only.
No raw bytes or source data echoed. No proof synthesis.

Bounded ≤4 disclosures, canonical/raw request ≤8MiB (actual each E/D cap
also applies), ≤2MiB source, ≤64 selected lines per disclosure,
≤256 clipped fragments total and ≤514 cuts, output ≤1MiB including LF.
Work over supplied bounded verified slices only; no dense enumeration
of hidden positions. Exact seven source pins preflight before executing
same held F buffer (upstream exact loaders check nested literal pins).
Trusted interpreter/OS/stdlib/entrypoint boundary; not sandbox.
Malformed/shape/pin/overlap/digest/cap mismatch fixed sanitized refusal
exit2 with no stdout. Only one fixed consumer, no generic operations,
network/install/runtime activation/provider/native/registry/merge/deploy.

Fixed falsifier: two 3-byte synthetic lines. Each disclosure covers three
bytes; complementary selections complete target six bytes, repeated same
line only three covered and three withheld. Full union of separately
valid partial disclosures with wrong internally committed source SHA
refuses; prior D/E individually partial cannot establish full consistency.
Independent dense tiny byte-position oracle (unit tests only), 16 seeded
controls, actual four 64-line selections (256 fragments), actual 2MiB
selected source, CRLF/multibyte/rejected/unterminated seams, empty, stale
receipt/wrong root/different target/prove/overcap/duplicate key refusal,
benign dependency tamper marker never activated. Eight new methods,
two fixed CLI fixtures; upstream replay not new method credit.

From extraction root:
    sha256sum -c portable_lattice/l16/same-root-disclosure-union/SHA256SUMS
    cd portable_lattice/l16/same-root-disclosure-union
    python -B -m unittest -v test_union
    for n in union gap; do python -I -B disclosure_union.py < "$n.json" | cmp - "$n.expected.json"; done

Exact prior F #83 parent 57135b96c80243de738a8b1cf65efad01c8875f4,
source ZIP SHA bdf55dd7f32b9ae7387d8b625969b1013fb8d24a6552c20d9c7f3d3df5ba3dca,
Git blob 48e5a6dc5dcdbe45dbb87904eb0e8aa2fc3f3004, 36644B, immutable
remote readback exact. Observe main3773e1c2ff2301219792fc6ee3db1a92078167be,
claim #1 8269741592. All unchanged dependency source embedded archive
only, not separate edits. No live source access or main/native adoption.
