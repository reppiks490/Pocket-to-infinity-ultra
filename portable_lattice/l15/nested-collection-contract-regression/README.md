# L15 V4-F — nested collection evidence contract regression
Fixed offline synthetic comparative evidence report over actual corrected
L15-E twice. Caller explicitly selects one original before/after side from
each independently pinned E receipt. This compares independent supplied
collection audit sides under unchanged literal collection criteria and a
new common evidence contract, not source chronology, inferred schema,
record/array/document identity, missing item inference, repair, migration,
selection, source truth/completeness, authorization or actual action.

Input exactly {before,after,contract}. Both sides exactly
{request,stdout_sha256,selected_side}: unchanged corrected E request, full
actual canonical compact sorted ASCII stdout SHA including LF, literal
selected_side before or after. Same exact canonical collection_path,
raw_cardinality, object_cardinality, and nested document_field,parent_path,
child_contracts,witness_subset. Both original E sources may be different
from one another or the comparison sides, no asserted identity. Explicit
contract {rejected_policy,min_accepted_documents,min_reached_arrays,
min_array_documents,min_reached_document_fraction,
min_both_within_array_fraction,min_every_array_within_document_fraction}.
Rejection policy strict_no_rejected or accepted_only. Positive accepted
doc floor 1..256, reached array floor 1..2048, array-document floor 1..256.
Fractions exact {numerator,denominator} integers 0<=num<=den<=1e9, den>0.
No inferred or automatically selected threshold.

Exact original E caps per request 2MiB+4096, total outer raw/canonical
<=2*(2MiB+4096)+4096. Original each source <=256KiB/256 physical lines,
inner original node/depth/cardinality caps, max 2048 reached terminal
occurrences, 8192 traversal states. Outer request metadata strict UTF8,
duplicate keys, integer-only numeric tokens, no -0, portable exact range.
Raw accepted scalar envelope original quarantine grammar deliberately
separate: irrelevant outer integer up to 512 digits excluding minus,
outer finite reals within original lexical caps. Selected encoded inner
document alone portable int ±(2^53−1), inner finite real lexical<=512,
duplicate-key/nonfinite refusal. Corrected E outer compatibility preserved.
Eight exact literal original source lengths/SHA before activation; same
checked buffers staged fresh privately, two fixed corrected E CLIs -I -B,
minimal environment, fixed outer producer deadlines, original nested
dependencies retained. Verify actual complete stdout, actual request and
upstream receipt digest labels and actual schema/unchanged range metadata,
original staged bytes unchanged. Trusted OS/interpreter/stdlib, not a
hostile runtime sandbox. No arbitrary caller code/path/dispatch.

Independent reconstruction of each selected source complete supplied
prefix+suffix literal chunks, canonical base64, offsets, byte counts,
per-chunk and full source SHA; direct LF boundaries incl CRLF and final
unterminated record. Exact original quarantine parses and separates
accepted/rejected physical records; only selected encoded field of accepted
scalar envelope parsed with selected inner grammar. Independent breadth
by path depth typed traversal, exact collection path failure counts and
terminal types, actual arrays only; full independent raw/object joint
3×3 exact matrix, typed item counts, empty/no-object/nonobject array counts,
complete document support and every reached-array condition, independently
recompute explicit caller child subset qualifier. Match entire selected
actual E side report byte-level typed JSON semantics; terminal absence/null/
wrong kind does not fabricate empty array or eligible object.

Three caller evidence criteria: reached-doc coverage (#accepted docs with
>=1 reached array / all supplied accepted docs); both-within arrays (#actual
arrays meeting both original raw and object ranges / actual reached arrays);
every-reached-array both-within docs (#docs with >=1 reached array and all
reached arrays jointly within ranges / docs with >=1 reached array).
Below accepted doc floor withholds all; strict rejected policy withholds
all when any rejected physical line; accepted-only retains explicit
rejection counts without implying source-wide coverage. With sufficient
accepted docs, evaluate coverage separately even if no arrays; conditional
criteria withhold at zero or appropriate positive below-floor denominator.
An observed empty array can meet declared 0/0 cardinality; no reached array
can only withhold conditional conformance. No vacuous every. Exact Fraction
comparison, definite failure precedence else withheld else met. Met→not_met
definite_regression; not_met→met definite_recovery; becoming withheld from
met/fail distinct, newly met/fail after withheld distinct. Counts/rates
remain descriptive; exact signed numerator/denominator and reduced rate
delta only if both positive denominators, null otherwise. Output only
explicit request/actual stdout hashes, anonymous clause statuses/reasons,
aggregate count deltas including empty/absent/wrong/missing branch and
raw/object joint matrix, no raw values, paths, names, IDs or witness
coordinates. Hashes may be guessable; synthetic non-sensitive scope only.

Falsifier reached-array conformance remains1, document coverage drops
from1 to1/2 and definite coverage regression, not a conditional
conformance regression. Observed empty array conforming under min0/max0
versus no reached array eventually withheld; strict rejected distinct,
same positive conditional rate but fewer arrays below evidence floor
withholds. Actual independent 512-digit negative irrelevant OUTER scalar
accepted while selected encoded document remains inner portable; explicit
opposite selected E sides; four seeded direct recursive counts and actual
1000-item boundary, stale receipt/changed valid ranges/malformed thresholds,
eight valid-input exact dependency mismatch marker refusals. Eight new
methods and five exact CLI fixtures; prior source methods not new credit.

Replay:
    P=portable_lattice/l15/nested-collection-contract-regression
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_regression.py"
    for x in coverage-regression empty-vs-absent strict-rejected wide-outer-floor selected-side; do
        python3 -I -B "$P/collection_regression.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, exact #147 parent fc6846e5934e80849504ee32985d3642c3d9809a,
observed main4ff1dbeb0317518c67649ebd606c37cbd8c9fac3. No public claim/write,
held source, network/provider, install, native/registry/merge/deployment.
