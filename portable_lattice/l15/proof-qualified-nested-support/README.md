# L15-V4-D — proof-qualified nested support

Fixed offline content-binding consumer joining actual L15-C source-bound
nested joint support and actual L16-D verify-only selected physical-line
receipts. C has the complete caller supplied raw source; D separately
verifies selected raw lines against a caller-pinned physical root. This
does NOT protect source privacy, recover unprovided bytes, certify
external completeness/authenticity, infer document identity, modify a
proof/source, select an action or authorize anything.

Input exactly {nested_request,nested_stdout_sha256,before,after}.
nested_request is unchanged C, with exact supplied before/after resume
requests, explicit encoded JSON field, typed parent path, child contracts,
selected subset/mode. Each before/after exactly {request,stdout_sha256},
request unchanged D operation "verify" with caller expected_root, proof
and already selected raw physical lines. All three SHA256 pins refer to
complete original canonical sorted ASCII CLI stdout INCLUDING LF.
D prove is not allowed in this consumer; proof generation is exercised
only for synthetic test fixtures. No inferred or caller-selected
executable source. All nine exact literal dependency lengths/SHA checked
before activating either producer; same held buffers staged privately,
actual C once and actual D verify twice, fixed -I -B, reduced environment.

Independently reconstruct exact complete caller supplied C chunks from
canonical base64, offset/length/SHA, physical LF boundaries including
CRLF and final unterminated nonempty line. Actual C validated both
resume and original quarantine; reconcile all accepted/rejected ordinal
bindings, complete physical inventory SHA, canonical encoded document
hashes and accepted document list SHA. Compute full domain-separated
L16 physical-line root independently over these exact C bytes and
actual C accepted/rejected classifications, including offsets, physical
lengths, status/reason and LF flag, ordered tree pair/odd/empty grammar
and header counts/source SHA. Require exact root and header equality
against actual D verified proof; do not rely only on claimed header
identity or selected-line equivalence. Each selected ordinal/raw/offset/
length/digest/status/reason/LF must equal the corresponding supplied C
physical occurrence. Actual D verification receipt selected count,
selected accepted/rejected count, bytes and proof SHA reconciled.
A mathematically valid alternate selective proof with same claimed
header and unchanged selected bytes but different undisclosed sibling
tree refuses. D's selective whole_source_verified remains false: this
consumer separately has the entire caller supplied C source, not
hidden data.

For every accepted document independently traverse exact typed parent
path with literal key/index/any-index; no pairing by inferred identity
between snapshots. Compute all three selected child-subset support modes
present/nonnull/conform; verify actual C total eligible-parent/document
denominators, per-mode counts and exact original three fractions
(including null denominators), full selected witnesses first8 and omitted
count. Then partition requested mode over the independently verified
selected accepted physical occurrences vs other supplied accepted
occurrences, no credit for rejected physical lines. Per side three
anonymous aggregate sets: full_supplied, proof_backed, other_supplied;
each counts accepted/eligible/qualifying documents and eligible/
qualifying parent occurrences. Counts conserve exactly. Separate selected
and other supplied accepted/rejected physical lines and byte counts.
An unselected document remains C-verified in full supplied input, not
proof-backed by these particular selected-line receipts. Duplicate equal
bytes at different ordinals are distinct supplied occurrences.
Explicit empty count is zero, no rates on undefined denominator.
No raw payload, documents, identifiers, ordinals, paths, field names,
per-document digests or witness material emitted. Request and actual
receipt digests are reproducibility labels, not privacy promises.

Falsifier complete supplied nested support and selected counts equal on
both snapshots, but a selected qualifying document vs selected
nonqualifying document changes proof-backed support 1→0; full support
remains1, other supplied becomes1. Additional exact D verify accepts
self-consistent alternate hidden tree with same header/digest label
and selected bytes, independently computed complete C root refuses.
CRLF/rejected/final unterminated, empty/all rejected, duplicate equal
lines, literal dot key/numeric key vs index, Boolean/int/real and
nullable contract, actual 64 selected of65 (beyond C witness cap),
five seeded independent direct recursive controls and nine valid-input
benign dependency marker gates. Eight original distinct methods, four original fixed
CLI fixtures; test-first missing entrypoint red, independent actual
upstream receipt field correction verified before full suite. No
upstream test credit.

Bounds original C each supplied source ≤256KiB/256 lines, D ≤64 selected,
outer raw/canonical ≤6MiB, C request ≤2MiB/result ≤4MiB, each verify
request ≤3MiB/result ≤1MiB, output ≤256KiB, fixed180s producer deadlines
and inherited nested bounds. Strict outer UTF8, duplicate keys,
integer-only metadata including -0/decimal/exponent refusal; inner
portable numeric/scalar limits and strict actual original grammar.
Malformed shape, receipt, scope, source, root or pin fails closed exit2
static stderr/no partial stdout. Trusted interpreter/stdlib/OS and
entrypoint; not hostile-host sandbox. No network, provider, installations,
credentials, native, registry, merge, deployment or adoption.

Exact original #147 f54dc5b7192ee9a26470e445b5d51dfba0cdc4ab
and #83 5dcdb556af17d64d2c27f2475dfe4f87fc5c7422. SOURCE_PINS lists exact
direct immutable Git blobs/bytes/SHA. Existing dependency source copied
unchanged inside archive only; no loose edits. Current integration lead
retains adoption ownership.

From extracted root:
    P=portable_lattice/l15/proof-qualified-nested-support
    sha256sum -c "$P/SHA256SUMS"
    python -I -B "$P/test_proof_support.py" -v
    for n in coverage-shift duplicates rejected-empty unselected-support wide-outer-scalar; do
      python -I -B "$P/proof_support.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

## Compatibility correction R2 (source candidate; prior receipts remain historical)

The published original at #147 1e6fc6fc689d5a554ea0fb1fa9a48d67aedfad89
used the selected nested-document portable integer parser prematurely
on the complete accepted scalar envelope. That could reject an otherwise
accepted supplied outer scalar irrelevant to the explicitly encoded
document, e.g. 9007199254740992. Actual C and D verify receipts both
qualified in a reproduced original red case. R2 separates accepted
outer scalar parsing (original L16 512 digits excluding minus sign;
finite real lexical≤512, strict duplicates/scalars) from selected
nested portable parsing (unchanged). No other semantics changed.
One new focused compatibility method exercises this integer and a
negative 512-digit irrelevant scalar under actual C/D receipts, and
confirms the selected nested over-limit integer still refuses. Existing
eight methods and four exact fixtures unchanged; R2 adds one fixed
wide-outer-scalar CLI fixture. Old source ZIP ac1ae3c2fabb38ac58c064be7a2619cb025c9955c2c709710dda0df645b9cd18
remains unchanged and qualified only for its historical tested scope.
No implicit replacement of prior immutable source-map or joined receipts;
new source/test and new fixture paths require explicit updated pin and
fresh independent qualification before any adoption.
