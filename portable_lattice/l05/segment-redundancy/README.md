# L05 V3-D — explicit hypothetical segment omission sensitivity

Original L05-C qualifies complete caller-anchored supplied-byte custody
across multiple independently anchored segments, without choosing among
conflicts. This follow-on measures redundancy of that exact complete
supplied baseline under explicit nominated hypothetical segment omissions.
No actual deletion/removal, file mutation, preservation guarantee,
missing-byte recovery, repair recommendation, source authenticity,
source completeness, immutability or actual historical inference.

From verified extracted source ZIP root:

    python -I -B portable_lattice/l05/segment-redundancy/redundancy.py < portable_lattice/l05/segment-redundancy/example.json
    python -I -B portable_lattice/l05/segment-redundancy/test_redundancy.py -v

Request exactly custody_request (original exact L05-C entity, anchor,
expected_end, segments with each exact A chain and caller-pinned A
canonical receipt digest), original_c_stdout_sha256 (lowercase exact
SHA256 of actual L05-C raw CLI stdout **including terminal LF**),
nominated_segment_ids (0..4 distinct existing literal IDs).
No implicit nomination, no segment list hidden mutation. Duplicate/missing
ID, incorrect actual C digest, malformed input/receipt, invalid Unicode,
noninteger numeric metadata, lexical negative zero or cap refusal -> exit2
with one sanitized stderr error and no partial stdout. Actual source
must be supplied; a hash alone cannot reconstruct bytes.

Actual pinned C revalidates every supplied A segment before determining
global caller-anchor-relative completeness. If baseline is incomplete,
return withheld_incomplete_baseline with exact baseline digest/count/prefix
and null scenarios/minimal sets; no counterfactual omitted replays, no
conflict elimination masquerading as recovery. Valid empty expected window
and empty segment list qualifies as supplied empty baseline only. For
complete baseline, enumerate all inclusion subsets of 0..4 explicitly
nominated omissions (1..16 total actual C calls; empty omission uses
already computed original C). Each detached request is the original
expected entity/anchor/end unchanged, filtered only through exact omitted
ID equality, remaining entries and declared A receipt hashes unchanged.
No filesystem deletion, source data mutation, external operations or
selection of better custody.

Independently validate complete original full entry bytes: canonical base64,
raw payload hash, exact framed SHA-256 domain, entity, unsigned sequence,
revision identity, payload byte length and predecessor digest. Require
identical canonical full row for copies at same coordinate; no reused
revision at different coordinates. Every original coordinate/adjacent
digest link and explicit segment anchor must be exact. Then retained
qualified coordinate set is union of remaining complete exact segments.
Independently derive all physical supplied row/copy counts, payload-byte
counts, sparse missing ranges (no dense expansion of safe integer gaps),
spans of digest-linked adjacent coordinates, expected anchored prefix count,
end and digest, unresolved anchor coordinates and global complete status.
Compare complete C counts/spans/prefix, gap/first-break semantics and
anchor link outcomes on every detached actual C replay, including
baseline. Gap before a later local span never becomes a qualified
continuation. All retained segments are independently actual C certified;
the diagnostic makes no claim any missing row is deleted or recoverable.

Each scenario reports omitted nominated IDs, exact detached request and
actual C stdout digests, retained segment count, qualified coordinate count,
sparse missing ranges, anchored prefix, verified local spans, unresolved
anchor count/coordinates, and complete-relative flag. No raw payload bytes,
raw revision identity or full supplied entry echoed. Hashes/labels can
still be sensitive and not authenticity proof. Find exact
inclusion-minimal nominated omission subsets losing originally qualified
coordinates, shortening originally anchored prefix, or losing complete
status. For every minimal subset, report actual C digest and each
drop-one omission scenario's digest, qualified count, prefix count and
complete flag proving proper immediate subsets do not lose that measure.
These are descriptive dependencies on the supplied copies only, not
instructions to retain or omit any segment.

Exact falsifier: duplicate copies A and B each carry [1,2]; uniquely
supplied tail carries [3,4] with exact anchor2. Original complete4, either
copy alone can be hypothetically omitted without loss. Omitting tail
alone shortens anchored prefix to2; omitting both copies loses initial
prefix and leaves 3..4 verified local but unanchored with unresolved anchor.
Minimal subsets [tail] and [copy-a,copy-b] under all three loss metrics.
Incomplete/conflicting original example withholds all sensitivity instead
of selecting conflict removal.

Bounds: up to16 original segments, 4096 original supplied rows, 2MiB
aggregate decoded payload including duplicates, inherited A per-chain
caps, 6MiB wrapper raw/canonical input, 4MiB output. 0..4 nominees,
<=16 actual C replays at 30-second deadline each; sparse sorted supplied
coordinates only, no dense expansion even large safe-integer expectation.
Source-only bounded synthetic work, no external calls.

12 actual test methods, 7 seeded complete small interval cases; independent
framed A entry oracle plus direct dense coordinate-set oracle only for
tiny test data and actual separate C invocations at every scenario,
verify exact scenario hashes, all minimal drop-one witness controls,
copies/tail and conflicted baseline, huge sparse incomplete, empty
window/nominee, 4 nominee 16 scenario bound, near-safe-int endpoints,
pin alteration/missing three-source controls, strict refusal/no raw echo.
Controls not additional test methods.

Trust boundary: exact three literal original source paths with bounded
size+1 reads, hard-coded SHA256 all checked before any activation; only
verified in-memory bytes staged to a private fresh temporary directory.
Literal -I -B fixed C CLI argv reduced PATH/LC_ALL/TZ. C independently
binds exact A/root source. Trusted host/interpreter/stdlib required, not
sandbox. Original sources embedded in standalone ZIP only, not loose
replacement. No arbitrary execution, provider, install, registry, native,
or deployment.
