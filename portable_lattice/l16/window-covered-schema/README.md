# L16 V4-K — custody-window-covered observed schema
Fixed offline synthetic comparison of two independently qualified custody
views of the SAME caller-pinned source root. Equal clipped byte totals and
even equal complete accepted row counts do not establish equal observed
scalar schema. J reports byte and handoff custody, L01 profiles supplied
rows; this consumer links them without inventing a record or borrowing
disclosure from the alternate view. Not evidence of evolution of a source,
authenticity, schema compatibility, actual source recovery, privacy or
completeness. No raw source, actual archive, provider, install or deployment.

Input exactly {left,right,fields}. Each side exactly {request,receipt_sha256}
where request is original exact J and receipt SHA256 of its complete canonical
sorted compact ASCII receipt without LF. Both expected ranges exactly [0,
committed byte count), same explicit root and actual identical header source
digest/length/physical classification counts. Each J must qualify its
actual H/F/E/D chain and whole receipt pin. No complete data source is
requested or reconstructed. Source max 256KiB, committed 1..256 lines,
2..4 ordered J windows each, 1..4 partitions each; total raw and canonical
request <=4MiB; no empty physical source. J original nested bounds retained.
Fields explicitly ordered, distinct 1..8 literal UTF8 strings <=128 bytes
(including empty key if caller asks). Duplicate JSON keys, noninteger
outer tokens, negative-zero outer metadata, malformed UTF8, incompatible
root/header, malformed receipt and out-of-bounds input refuse exit2/no stdout.

Before activation ten exact literal source size/SHA checks; compile the
same checked J, original quarantine and landed original L01 source buffers.
J retains original fixed dependency checks. Trusted OS/interpreter/stdlib,
not a hostile sandbox. SOURCE_PINS records immutable refs, blobs, sizes,
hashes. No held variant or input-selected code. Test-only synthetic producer
generates original proofs and actual H/J receipts; not a new upstream test
credit. Reconcile J exact byte count directly from each own declared
partition's clipped selected proof metadata and exact supplied line bytes.
Across sides identical disclosed ordinal must have identical complete
metadata and bytes; actual J global geometry over provided union.
Clips sorted disjoint within one side. Only when own covered length equals
the full physical line (incl LF/CRLF, or actual unterminated bytes), consider
classification. No lending raw bytes outside own declared clips, no lending
between sides. Fully covered rejected lines retained as separate counts,
not parsed as records. Partial, disclosed-zero, and undisclosed lines separate.
Whole-source header counts are caller-root commitments, not completeness or
independent source observations. Independently reconcile per-side known +
declared unverified + undeclared gap bytes and physical-line buckets.

For fully covered accepted lines, actual pinned original quarantine parses
exact raw line, project caller named fields into neutral ordinals f0..f7
(no absent-value imputation). Actual original L01 compare API on two typed
supplied projections; cap 128 projected accepted rows each. L01 original
supported selected value bounds: exact safe int ±(2^53−1), UTF8 text<=4096,
finite reals, distinct bool/int/real/string/null. Any unsupported selected
value refuses rather than silently dropping a row. Non-nominated values
not passed to L01. Independent direct per-field state counts and exact
cross-product rate change, type presence and comparison availability checked
against actual L01 report. Nominated field absent on both sides has explicit
counts and null observed_changes (L01 does not emit an entirely absent field).
Empty accepted projection sets comparison_available false; defined zero
counts not misrepresented as comparisons. Output only caller/request/receipt
digests, counts, ordinal field states and anonymous observed-change labels,
no raw bytes/values/field names or physical ordinal IDs. Hashes could still
be guessable: these test inputs are intentionally non-sensitive synthetic only.

Falsifier: equal ten-byte covered rows integer/string, equal one fully
covered accepted line each, differing observed types; not actual source
change. Equal three-byte coverage, either one fully covered {} line or two
partial lines, comparison withheld. Typed false/int0/real0.0/null/absent/
string with rejected line and never-seen nominated field, multibyte/CRLF
and final unterminated supported by pinned custody. Independent dense
four seeded oracle pairs plus named typed case, original L01 count/rate
crosschecks, 128-row actual cap/129 refused, different committed root, bad
receipt, malformed fields, supported-value refusal, ten valid-request
benign dependency marker refusals. Existing upstream operations are
not claimed as new tests or deployed functionality.

Replay from package root:
    P=portable_lattice/l16/window-covered-schema
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_coverage.py"
    for x in schema-switch partial-coverage typed-states; do
        python3 -I -B "$P/covered_schema.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration and actual proof awaiting exact root review;
#83 parent 5dcdb556af17d64d2c27f2475dfe4f87fc5c7422 and canonical main
579642fb9836dc7d14ebabbcb6078a1c9cea3d70. No public claim/write.
