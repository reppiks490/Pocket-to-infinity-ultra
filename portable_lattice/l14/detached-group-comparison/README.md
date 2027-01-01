# L14-I: two independently admitted detached group comparison

Fixed synthetic verification-side consumer of two independently pinned
H detached nominated-group admission requests, under the same explicit
caller root and exact original header tokens. H checks one group from
one partition report. This checks the relation between two explicitly
nominated groups (possibly from distinct partitions) with only their
supplied row tokens. Distinct from G partition generation and C/D
direct B proof union/subset derivation. No generated new proof, full
table input, hidden row retrieval, parent/union/other group membership
verification, actual sharing, confidentiality/anonymization, history,
truth, source/root authenticity or external operation.

Exact request {left,right,expected_relation}; left/right each exact
{request,stdout_sha256}, request original H detached admission envelope,
digest lowercase SHA256 of actual H canonical compact ASCII-escaped
sorted JSON stdout including LF. Relation exactly one of equal, disjoint,
strict_left_subset, strict_right_subset, partial_overlap. Each actual
H invoked from four exact fixed reviewed runtime source files preflighted
by literal byte length/SHA before either activation. Same checked bytes
staged privately, fixed H -I -B subprocess reduced environment, timeout
30s per invocation. H actually verifies nominated B membership; H
structurally checks declared G partition report and embedded metadata,
but never reexecutes G or verifies parent/other groups/covered union.
Exact G source is TEST-ONLY (pinned and checked before synthetic fixture
generation), not staged or activated in production. Trusted runtime/
stdlib/OS, not hostile sandbox; no arbitrary code selection or dispatch.

Require both actual H receipts match caller pins, original row count
and column count agree, explicit caller expected root equal, exact
header tokens equal. Independently reconstruct only each actually
admitted selected proof with original A domain-separated header,
absolute leaf index/row count, pair/odd node framing and root. Available
nodes are selected leaf hashes, supplied sibling hashes, and computed
selected path ancestors. Never descend into a hidden sibling or guess
its children. Require independently recomputed same caller root and
equality of every common checked node coordinate's hash. On shared
selected absolute ordinals require exact token arrays, not merely
decoded scalar equality; empty overlap reports token-byte comparison
null, not a checked row equality. Do not use unverified metadata from
other groups as a source of nodes. Actual H still checks canonical
independently pinned partition report metadata and its nominated group
root. No use of ordinary hashes to infer hidden content.

Report exact verified group left/right/intersection/left-only/
right-only/union/other-original row counts, relation and matches
expected relation. Valid same-root proofs with surprising ordinal
relation return valid-but-not-matching (not an invalid proof); stale
receipt, cross-root, altered tokens or contradictory checked nodes
refuse. Separately report declared parent counts/intersection/union:
they are structural claims, NOT reverified parent rows. Counts and
match flags only; no raw header/row tokens, row ordinals, labels, root
value, new proof or individual IDs emitted. Counts/digests are not a
privacy guarantee; synthetic non-sensitive input only.

Falsifier five equal typed rows, parent both [0,2,4], nominated group
index0 vs4: equal token content and parent overlap3, but verified group
disjoint and expected equal mismatch. Same index0 in both reports
matches equal. Partial and strict subset cases tested against original
absolute position sets. Original 1000-row case 0..499 vs499..999
intersection1 union1000, no claim that parent or union proof reverified.

Inherited H/B/A/inert 1000 rows/64 cols, each input <=1MiB canonical,
wrapper <=2MiB+2048 raw/canonical, 1MiB output; original typed canonical
token constraints and each proof <=16 ranges/320 siblings as H.
Noninteger numeric metadata, duplicate keys, malformed UTF8 and
oversize input, wrong relation/hash/root/token/group or exact dependency
mismatch refuse exit2 static stderr/no stdout. No real sharing,
provider/network/install, write to originals, native/registry/host
activation, merge/deployment.

Eight actual new methods, ten seeded independent position-set cases,
actual1000-row boundary, runtime-only no-G replay, four valid-input
changed/missing dependency controls, malformed and cross-root/token/
wrong-group/receipt refusal. Four fixed exact CLI fixtures. Initial
missing-entrypoint red, actual full suite green, clarified empty
overlap null and rerun; no upstream method-count credit.
From checked extracted source root:
    P=portable_lattice/l14/detached-group-comparison
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_comparison.py"
    for n in example-disjoint example-equal example-overlap example-subset; do
      python3 -I -B "$P/comparison.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Exact #141 origin 7879d2274f4d492fe22aac26655669acc0b98090;
main4b675a95af455ea347fd87db9b169e8325baa289. Local source-only review,
all original dependencies archive-only, no public writes yet.
