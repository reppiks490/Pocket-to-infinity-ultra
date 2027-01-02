# L16 V4 H — independent partition seam audit

Fixed synthetic, offline consumer of actual L16-F one-side qualifier,
actual E byte-cover and actual D verify-only physical proof. Unlike G
same-target disclosure union, each independently bound receipt must
correspond to one caller-declared ordered partition. Byte placement and
seam evidence are evaluated within each own declared scope, without
silently borrowing neighboring receipt evidence.

Exact input {expected_root,target,partitions}; target exact absolute
{start_offset,end_offset_exclusive}. Ordered partitions, 1..4, each
{range,disclosure}; range exact E {range_id,start_offset,end_offset_exclusive},
restricted unique ASCII identifiers 1..64; adjacent disjoint positive
ranges tile target exactly, no gaps, overlap, inferred positions,
reorder or omitted partition. Empty source has one [0,0) valid receipt.
Disclosure exact F one-side {cover_request,cover_receipt_sha256} or
explicit null missing receipt. At least one actual verified E receipt,
same caller-pinned root and exact header SHA/byte count/physical counts,
exact one requested E range matching partition. Receipt pin is actual
canonical sorted compact ASCII E output without LF; F qualifies actual
E/D and independently validates all slice/byte/count/hash geometry.
Missing receipt counts its entire exact partition as unverified,
distinguished from verified receipt with zero covered bytes. Nonempty
source cannot have empty target. Supplied full line proof bytes outside
its named range must not be borrowed to fill other partitions.

Independently reconcile all actually disclosed raw whole-line metadata
and exact bytes across receipts: same ordinal requires exact same metadata
and bytes; distinct disclosed ordinals ordered, nonoverlapping plus
minimum unprovided intervening line byte lengths, adjacent ordinals
must be contiguous even when committed by separate receipts. Unique
accepted/rejected selected counts may not exceed header. No inferred
missing ordinal data. Per seam, consult only each partition's own
clipped verified byte at immediately adjoining offset. If either
offset unverified, report withheld-left/right/both (no claim of line
boundary). If both verified in same committed physical line, require
consistent coordinates and actual byte checks; distinguish split CRLF
from other line interior (no UTF8 decoding or semantic parse). Distinct
physical line ordinals must be consecutive, exact offsets adjoining,
preceding LF supplied and verified. Inconsistent actual committed
geometry refuses whole diagnostic. No raw byte, line ID, raw line,
source slice hash or base64 output. Only receipt/root/request hashes,
partition ordinal/coordinates and coverage counts, seam states and
boolean supplied status. Hashes and offsets may still be revealing;
synthetic non-sensitive inputs only.

Independent complete target coverage only means provided bytes cover
every requested offset. Only when explicit target is entire committed
source and every byte covered by its own partition, incrementally hash
actually supplied clipped contiguous bytes in order (no concatenation
or hidden materialization); require equal committed header SHA, return
true; otherwise null. Not source authenticity, actual archive recovery,
storage validity or external completeness. Empty source digest check
is exact empty convention. Keep whole_source_verified false and
source_authenticity_verified false, no proof synthesis or raw output.

Falsifier 9-byte source three 3B lines, partition [0,6),[6,9).
Left discloses line2 vs line1, right line3 in both: exact aggregate known6
unknown3 in both but seam physical-line boundary vs withheld-left.
Other controls: split multibyte interior and CRLF separately; explicit
missing segment no outside byte loan; internally valid individual
partial proofs from malformed root whose separate disclosed ordinal
offset ranges overlap refuse together; actual wrong full header
digest refuses, empty/subtarget, strict parser and range/receipt
refusals. Independent dense tiny physical byte-position oracle on
24 seeded cases; bound 256 disclosed selected lines in 4 partitions,
2MiB source, repeated selected line exact case; seven benign dependency
marker refusals before any unreviewed activation. Ten new methods and
two fixed CLI fixtures, no upstream replay counted as new.

Limits: 8MiB raw/canonical wrapper, <=2MiB source; each receipt inherits
E/D limits of 64 selected lines, 896 siblings, 2MiB selected bytes.
Total at most 256 clipped fragments, actual selected raw count capped
8MiB, 1MiB output. Strict UTF8 duplicate keys, JSON decimal/exponent/
negative-zero metadata, stale digest, mismatched source or malformed
shape refusal exit2 sanitized stderr/no stdout. Seven exact reviewed
length/SHA runtime files preflight all before compiling held F bytes;
nested existing exact source checks retained. Trusted interpreter/
stdlib/OS, not hostile runtime sandbox. No arbitrary code/provider/
archive access, secrets, network, installs, mutation, registry/native/
deployment. Synthetic only.

Local source-only candidate #83 parent a0f74888734b55f96d64c0e178e2a5509d896a2d,
observed main 7e0c9df12939ebeedd7c6fee91b909bf3c54f4f7. Reviewed exact G
source closure extracted from source ZIP SHA256
5c417c2a56380558b42072108565d0de14317a26faec6e13c4605647dcd7bc85.
Only seven unchanged relevant runtime sources embedded, no G activation
or loose original changes. Local work only before root review.

Replay:
    P=portable_lattice/l16/partition-seam-audit
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_partition.py"
    for x in boundary withheld; do
      python -I -B "$P/partition_seam.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done
