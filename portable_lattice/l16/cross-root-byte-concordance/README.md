# L16-V3-F — detached cross-root byte concordance

Fixed offline synthetic consumer of two independently recomputed actual
L16-V3-E byte-range receipts and their actual D selective physical proof
checks. C multi-checkpoint full-source consensus, D selected physical-line
membership and E single-root coverage remain separate. This operation
compares only explicitly nominated equal-length relative byte positions
on two distinct caller-pinned roots; no line/record correspondence,
source identity, hidden recovery, authenticity, repair, external
completeness, provider/native/registry/deployment inferred.

Input exact left/right objects each {cover_request,cover_receipt_sha256}
and range_pairs. Each cover_request is complete exact E request (D
verify-only and exact receipt and ranges), caller supplies SHA256 of
actual E canonical compact sorted ASCII JSON without LF. Distinct
actual root digests required, not proof external authenticity. range_pairs
is explicit ordered full one-to-one bijection (1..8) across both sides'
existing named E ranges, exact objects {left_range_id,right_range_id}.
Each pair must have the same byte length, absolute offsets may differ;
relative positions paired literally, no inferred alignment. No output
range names, raw bytes, base64, line IDs or payload. No unknown source
material requested. Both empty sources necessarily have the same valid
empty root and are refused by distinct-root rule; no vacuous equal claim.

Actual E recomputation validates each disclosure via actual D (verify
only, no prove or C source materialization). Independently decode only
provided canonical base64, verify exact line length, absolute offsets,
hash and LF boundaries, then reconstruct exact original E per-range
verified fragments/metadata, covered contiguous run SHA, gap lengths,
range digest status, aggregate counts and full-range header consistency.
Overlay relative endpoints from disclosed fragments and pair range
boundaries. Four exact joint coverage lengths (both_known,left_only,
right_only,both_unknown). Compare bytes directly only in joint
disclosed intervals, no hidden gap byte expansion. Exact equal/different
observed byte counts, earliest relative equal/difference offsets if
any, no content values. Independent left/right covered count and joint
total conservation. Whole pair comparison equal/different only if
both complete; otherwise withheld_incomplete, even if observed difference
already exists (that separate flag is definite about disclosed positions
only). Matching partial overlap is not evidence of hidden equality.
All counts bytes, not Unicode characters/JSON semantics. CRLF, multibyte
UTF8 and rejected raw bytes may be split arbitrarily; no slice parsing.
Hashes and positions may still reveal low-entropy evidence; synthetic
non-sensitive use only.

Bounds: original E caps 8MiB each canonical,2MiB each source/selected
bytes,64 selected lines,8 nonoverlapping ranges,512 fragments and bounded
proof siblings; F outer16MiB raw/canonical, output1MiB incl LF. At most
8 full explicit range pairs, each side disjoint, aggregate requested
and actual joint comparisons <=2MiB. At most two sides' disclosed
fragment endpoints plus pair boundaries; no per-byte output, no
hidden expansion even on large gaps. Strict UTF8 duplicate-key JSON,
original exact integer parser, refusal on stale receipt, non-equal range
length, duplicate/missing mapping, same root, prove operation or malformed
bounds. Six reviewed exact source length/SHA preflight before same-buffer
E compilation, existing upstream fixed loaders recheck nested literal
sources. Trusted OS/interpreter/stdlib assumed; not a hostile sandbox.

Falsifier full two equal-length physical sources with same covered count
but actual changed rejected byte(s), compared with only identical
disclosed first line and hidden suffix. Partial whole comparison withheld,
not equality; separate observed-difference case also exercised. Shifted
full equal slice on distinct root, CRLF and multibyte seams, 20 independent
seeded dense byte-position oracle cases (test only), 64 selected lines/8
disjoint pairs, actual2MiB fully disclosed differing input, same empty
root rejection, stale/wire/duplicate mapping and benign dependency
tamper. Eight new test methods and two exact CLI fixtures. Representative
red before new entrypoint; no upstream test credit.

Run `python3 -I -B cross_root_concordance.py < full.json` or partial.json.
`python3 -B -m unittest -v test_cross_root`. Exact remote E dependency ZIP
1681d76b2b553189fa8b91d2718b0e8a34e5d9d212bfd24d75e2f559d9f7609c;
#83 exact parent81c78e5019204e16ee7afb03cf6bdb1202d293e2,
main8f347d2796d88a60ec35e991f1ba9a2014ed6abb, claim8257686742.
Original dependencies embedded unchanged archive only. No host/native/
main adoption, source authenticity, deployment or actual recovery.
