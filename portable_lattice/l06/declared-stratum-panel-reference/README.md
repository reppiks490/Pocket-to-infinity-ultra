# L06-V4-L — explicit repeat-panel strata and fixed reference handoff

Fixed offline synthetic downstream consumer of actual E5 fully reported
repeat-panel pairing. E5 reconciles L12-H with actual I at exactly one
unit-weight stratum; E7 uses a three-wave common cohort and unit weight;
K deals with explicitly hypothetical unknown Boolean outcomes. Here use
E5's fully reported two nominated repeat-wave roster, caller-declared
disjoint exhaustive grouping and fixed weights, and a separate actual
grouped I receipt. No inferred group, actual eligibility, missing outcome
imputation, actual selection, population estimate, probability or advice.

Exact input {e5_request,e5_stdout_sha256,strata,weighted}.
e5_request unchanged E5 (including actual H and I receipts), expected
SHA256 actual compact sorted ASCII E5 stdout including LF. strata ordered
1..4 exact objects {stratum_id,roster_ids,weight}; explicit unique nonblank
UTF8 label <=128 bytes, no ASCII control, unique membership across all
groups precisely the supplied baseline roster. Empty groups permitted and
must be retained. Caller weights integers 0..1e6, not Boolean, total>0.
No inferred stratification or weight calculation. weighted either null
on E5 withheld unknown, or exact {request,stdout_sha256} (actual I
canonical stdout including LF).

Eleven literal reviewed original executable source lengths/SHA verified
before any activation, same checked buffers staged in fresh private root,
actual fixed E5 CLI and (known only) I CLI -I -B reduced env, 180s each
(and original nested deadlines). E5 executes actual fixed H then I when
known, E5 unknown calls L12 only and second weighted I is not invoked.
Validate explicit caller partition even when unknown, require weighted null.
No automatically filled outcomes. Known E5 fully reported includes its
original conjunction flag which can be false/undefined, not interpreted
as exclusion. Known zero common eligible denominator still valid audit;
reference rates null, not zero.

Known grouped projection independently constructs the exact same supplied
roster (not only common rows): explicit eligible outcomes Boolean observed,
ineligible field omitted, never null/false coercion. Each declared stratum
one ordered list of rows sorted by literal Unicode codepoint roster ID,
stratum order as caller, two literal A candidate columns and cost0,
minimum_complete0, exact I analyses left/right and fixed matching caller
stratum weights; compare full canonical nested A/H/I request shape/rows,
including multiplicity and exact omitted vs false; genuine independently
valid wrong weighted I input refuses before weighted activation.
Actual I validates exact original A/H nested pins. Independent direct row
per-stratum both/left-only/right-only/neither completeness, absent/null/
observed state counts and TT/TF/FT/FF common paired cells, pooled exact
parity to actual E5 mapped OO/OM/MO/MM and membership, observed rates and
exact signed difference. Exact caller fixed reference weighted four cell
rates via Fraction; positive-weight no common pairs withholds entire
reference, no renormalization. Zero-weight rows remain in pooled counts.
No raw source, IDs, stratum names, row arrays or individual results in
output. Full canonical request and exact E5/weighted I receipt hashes
bind aggregate output; digests not privacy/authentication. Distinguish
weighted consumer invoked boolean; unknown output L12 only with weighted
null and no consumer invocation. No automatic dispatch/live/registry/
native/host integration, no deployment or merge.

Falsifier same exact E5 roster OM/MO, pooled TF1/FT1 signed0, explicit
disjoint strata a/b weights3:1 versus1:3 changes weighted signed
−1/2 versus+1/2, pooled unchanged. Empty positive-weight stratum wholly
withholds, zero-weight empty permits exact reference while pooled
unchanged. Disjoint eligible observed support yields matched known
zero common denominator/null rates; unknown yields L12-only withheld.
Independent direct Fraction controls three other caller weights, actual
64 supplied roster, genuine wrong rebound projection, incomplete/
duplicate/unknown roster, all-zero/negative/Boolean/overcap weight,
stale/lexical, two valid-input preactivation marker controls/restoration.
Eight new methods and four exact CLI fixtures, missing-entrypoint red
initial, no repeated upstream method credit.

Bounds inherited E5/L12 roster<=64, 8 selected waves/unknown cells,
L06 <=4 strata, 256 rows, original I <=512KiB input, E5 <=1MiB+4096,
outer <=1.5MiB+16KiB, producer stdout <=1MiB, output<=16KiB.
Strict UTF8, duplicate keys, integer-only metadata incl -0 refusal,
static sanitized stderr exit2 no partial output. Trusted Python/stdlib/
OS, not hostile sandbox. Synthetic only; no actual private user inputs.
Exact E5 immutable #150 6dde3f1c33d97a28f1a37dc005ee5f0151c683b1,
remote ZIP59453B SHA58035108462789cb2a9c90ba5b8d798b4a9ecca03f41446a08d9737b90fcc9b5,
L12 #13911f0798eba3405544e31fb22e2aa5a2b2b311efb and
L06 #124ce2edd48e8bd5269b6bc6bd7b54e1a07f146b1d4 exact loose runtime blobs,
main0359cc67963d70792794bb57d6944eaaf76f3589, lead #244974a16d00b3cae1427cc41becdf68536007853d6.
Eleven exact original dependencies embedded archive only, three exact
E5 synthetic seeds test-only. Existing L20 and lead admission untouched,
local pending root review; no public write.

From extracted root:
  P=portable_lattice/l06/declared-stratum-panel-reference
  sha256sum -c "$P/SHA256SUMS"
  python3 -B "$P/test_reference.py" -v
  for n in left-heavy right-heavy unknown positive-empty; do python3 -I -B "$P/reference.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"; done
