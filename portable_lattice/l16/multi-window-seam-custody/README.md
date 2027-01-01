# L16 V4 J — independently receipt-bound custody window handoffs

Synthetic fixed offline consumer of multiple actual H partition-seam
audits. An H receipt applies to one explicitly nominated byte window;
it cannot establish the consistency or seam custody between separately
received windows. This module audits the expected span, exact ordered
disjoint declared windows and their handoffs without inventing
missing windows or bytes. Distinct from G same-target disclosure union,
H one-window partition seam audit, I revision-binding and L05 sequence
chain custody. No raw source/line IDs, actual archive access,
retention edits, missing-byte recovery or authenticity inference.

Input exact {expected_root,expected_range,windows}; expected_range
absolute {start_offset,end_offset_exclusive}, 0<=start<end<=2MiB.
2..4 windows explicitly in order, each {seam_request,seam_receipt_sha256},
exact original H request and actual canonical compact sorted ASCII H
receipt SHA256 WITHOUT LF. Same caller-pinned root and all actual
supplied header source SHA, total byte count and classification counts
must match. Each H actual audit independently recomputed and entire
receipt matched. Positive window targets within expected span,
nonoverlap and no automatic reorder. Gaps at leading, trailing or
between windows permitted and output as exact undeclared coordinates.
Undeclared gap bytes distinct from unverified bytes inside declared
window (including missing own partition receipt). No jumping across
gaps or merging partial windows into a new proof.

Actual H verified F/E/D own-scope clipped evidence independently
requalified for every present partition receipt. Compare H receipt per
partition coverage, exact actual internal selected seam status and
count conservation. Across all supplied whole physical-line proof
metadata, repeated ordinal must carry exactly equal metadata and actual
raw line bytes, distinct disclosed ordinal geometry must remain
nonoverlapping, possible minimum intervening line lengths and exact
adjacency for consecutive ordinals; unique accepted/rejected counts
bounded by header. This cross-window consistency can refuse individually
valid partial receipts against one internally malformed root; no hidden
byte inference or proof synthesis.

For each adjacent-window handoff only check each window's own adjoining
clipped byte in terminal/initial declared partitions. Both known:
same physical line interior, CRLF-interior if actual adjacent bytes
are CR/LF, or consecutive physical-line LF boundary with exact
coordinates and metadata. Missing either clipped byte withheld-left/
right/both regardless of bytes disclosed outside own scope. If windows
separated, handoff undeclared_gap and both side presence indicators
null (not a claimed failed or verified seam). Do not borrow independent
receipt raw full-line bytes to fill another window or partition.
Internal H seam counts separate from inter-window handoff counts.
Output only expected/declared/covered/unknown counts, gap coordinates,
window/partition ordinal count/receipt hash, seam status and
booleans, no raw content/bytes/line IDs or raw source slice hashes.
Hashes/positions may still be guessable; synthetic non-sensitive only.

Exact covered + within-window unverified + undeclared gap = expected.
Complete span coverage Boolean separate from committed-source consistency.
ONLY if expected exact whole source AND every byte covered by its own
window/partition, stream SHA256 over supplied contiguous verified clips
without concatenating or materializing hidden data; require equal
committed header hash and emit true. Otherwise null. Even complete
hash consistency is not source authority, actual archive availability
or external completeness; whole_source_verified false.

Falsifiers: three actual 3-byte lines, equal covered6 and undeclared
3: adjacent [0,3),[3,6) has physically verified handoff and trailing
gap; [0,3),[6,9) has inter-window undeclared gap, no seam assertion.
Same tiled windows [0,6),[6,9), equal known6/inside-withheld3:
left receipt line1 vs line2 changes handoff withheld-left vs verified
boundary, no borrowing. Individually valid H partial receipts with
cross-window conflicting ordinal offsets refuse; full wrong hash
refuses. CRLF/multibyte interior and internal seams, subtarget fully
covered keeps full hash null, distinct root, malformed/digest/layout
refusals; 16 independent tiny physical-position oracle cases, actual
1024 selected fragments (4x4x64) and 2MiB source/duplicate same-line
proof boundary; eight benign dependency marker refusals. Ten new
methods, 3 fixed CLI fixtures. Initial missing entrypoint red; no
additional prior upstream method credit.

Bounds 2..4 H receipts, each<=8MiB raw/canonical, original <=4
partitions/H, <=64 selected lines per E and <=2MiB source, aggregate
1024 clipped fragments, outer raw/canonical<=32MiB+8192, output<=1MiB.
Strict UTF8, duplicate keys, original integer lexical parser rejecting
decimal/exponent/-0/nonfinite; mismatch/invalid/refusal exit2 with
sanitized stderr/no stdout. Eight exact reviewed runtime size/SHA
preflight before same held H compile; nested fixed F/E/D/C/B/A/root
loaders retain exact checks. Trusted interpreter/OS/stdlib, not hostile
sandbox. No arbitrary source/dispatch, network/providers, install,
activation, native/registry/merge/deployment.

Exact H #83 fe58db2f46d598350ce31f0868df18beec77929b source SHA
0f6bc5586f4ae91c5a21906874146ed2e1fe48f880a1615ee4651e9dd8b21511.
Current observed parent #83 73d5292cbeb76dbf759681376eda475cc37768aa
and main 2f6c46ea65f7f73abff9eef73083c10e77f517a9; I path unchanged,
not runtime dependency. Local scope awaiting root review. Exact
eight runtime sources embedded only. Retention archive untouched.

Replay:
    P=portable_lattice/l16/multi-window-seam-custody
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_windows.py"
    for x in adjacent gap withheld; do
      python -I -B "$P/window_custody.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done
