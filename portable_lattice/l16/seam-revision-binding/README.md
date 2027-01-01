# L16 V4-I — explicit seam-adjacent selected revision binding

Fixed offline synthetic two-family consumer of actual L16-H partition
seam audit and actual L05-I detached D/G selected-byte binding. Neither
consumer alone can assert whether the exact adjacent bytes in independently
receipt-bound partitions also occur in the caller's selected revision
payload binding. No source/revision identity or authenticity inference,
actual archive access, hidden reconstruction/recovery, actual history,
routing, installation, or provider/native/registry/deployment.

Exact input {seam_request,seam_receipt_sha256,binding_request,
binding_stdout_sha256,expected_root,nominations}. Exact actual H canonical
compact sorted ASCII output digest **excluding LF**, actual I canonical
stdout digest **including LF**. Complete original H and I requests and
nested D/E/G pins; same caller root explicit in all three. Actual H and
I called in fixed reviewed source closure, H verifies F/E/D evidence,
I verifies original actual D selective membership and original G detached
metadata frame/selected payload byte membership. No whole-source or
complete chain custody implied. Exact same committed header source SHA,
byte count and counts for every supplied H and I physical proof. All
11 reviewed literal unique runtime source size/SHA checked before held
H/I same-buffer activation; H and I nested fixed loaders retain original
checks. Trusted OS/interpreter/stdlib, not hostile sandbox.

Caller nominations 1..3 distinct existing seam ordinal, each exact
{seam_ordinal,left_line,right_line}; line is explicit corresponding
physical ordinal positive integer, or null **if and only if own H
partition evidence on that side is missing**. No inferred mapping or
automatic nomination. I original explicit line→sequence bijection
already verified onto both selections. Independently reconstruct
selected physical bytes from canonical supplied base64, verify exact
length/SHA and compare full metadata/raw bytes for identical ordinals
across H and I disclosures; all provided distinct ordinals must retain
valid nonoverlap/minimum intervening geometry and contiguous adjacent
coordinates, combined source counts conserve. Independently recheck
I mapping onto physically selected lines and supplied G selected
payloads, exact per-line raw byte equality and I bound count/bytes.
No raw bytes or line IDs/sequence IDs emitted.

For each adjacent seam coordinate consult only exact clipped own-side
H partition evidence at k−1 and k; do not lend neighboring receipt
bytes or I proof bytes. Independently check entire H seam status
(boundary, interior including CRLF, or withheld side) against actual H.
Explicit asserted physical ordinal must match that actual adjacent byte
geometry; mismatched assertion refuses entire diagnostic. When a side
is verified in its own partition, require same committed physical
ordinal, metadata and raw byte equality for membership in I selected
binding. Identical duplicate raw bytes at another ordinal do not count.
Same-line across CRLF seam can be bound on both sides with one I
selected line; counts are seam-side occurrences, not unique lines.
When own H side is missing, status withheld regardless of independently
available I proof. Nonmember of I selection is not evidence of invalid
payload or absence from unseen history. Whole seam both-bound, left-only,
right-only, neither only where both H sides supplied; if either withheld,
whole classification withheld. Output only aggregate seam geometry,
side counts and whole-seam classification counts plus receipt/input
digests and static limitations. No raw identifiers, raw content, hash
over hidden data or inferred trust.

Falsifier same H boundary with both adjacent line bytes provided:
I selects both vs selects left only, counts change both-bound→left-only.
H missing left side stays withheld even if I independently binds it.
Equal duplicate raw lines at different ordinals do not substitute.
Same-line CRLF and 3 distinct seams, 12 independent tiny physical
byte-position synthetic oracle cases, actual64 mapped lines/three seams,
stale root/digest, mismatched assertion, unknown/duplicate nominations,
cross-root, benign marker refusal. Eight new methods and three fixed
CLI fixtures. Test-first missing entrypoint red, upstream reused
execution not new method credit.

Bounds H request<=8MiB, I<=24MiB+4096, outer raw/canonical<=32MiB+8192,
output<=4096B. Original <=2MiB source, H <=4 partitions/256 clipped
fragments, I <=64 selected lines/payload max64KiB, D 10000 lines and
G 2048 chain entries. Strict UTF8, duplicate key, float/exponent/
negative-zero metadata refusal. No actual archive data, hidden byte
materialization, source change, arbitrary code or caller path,
registry/native/merge/deploy. Synthetic only; digests/metadata not
privacy or authenticity.

From extraction root:
    sha256sum -c portable_lattice/l16/seam-revision-binding/SHA256SUMS
    cd portable_lattice/l16/seam-revision-binding
    python -B -m unittest -v test_seam_binding
    for n in both-bound one-bound withheld; do python -I -B seam_binding.py < "$n.json" | cmp - "$n.expected.json"; done

Exact H #83 fe58db2f46d598350ce31f0868df18beec77929b ZIP SHA
0f6bc5586f4ae91c5a21906874146ed2e1fe48f880a1615ee4651e9dd8b21511,
blob e4ce970704f3af970f750d2ef972850f22a0c349 41881B.
Exact I #111 40fe2b7d284047167a2efb4f3deeb975888af277 ZIP SHA
4f4a7505dcf7d9f1779646dab05fb499e1c0b9ab546d7c8347f0cc75f1d936a2,
blob bcc267b67e1dc95993823a341c70c120d0f0c3a3 36160B.
Both exact remote copies independently matched; 5 identical overlapping
original sources deduped by exact bytes, 11 unique runtime deps embedded
only. Main observed 4b675a95af455ea347fd87db9b169e8325baa289.
Local preregistered scope approved; no public write/claim, held unrelated
artifacts and retention untouched.
