# L15 V3-C: source-bound nested joint support

Exact physical custody to actual nested joint-support report. L16 intentionally
accepts only scalar JSONL object envelopes and rejects direct nested values
as non_scalar. This tool **never** treats a direct nested JSONL row as an
accepted nested document. Caller declares one literal document_field that
must be a string holding strict encoded JSON, for every accepted scalar
envelope. No inferred format, arbitrary embedded string parsing, flat
projection or discarded accepted rows. Other scalar envelope fields are
not selected into the nested document. Missing/null/non-string field,
malformed/duplicate/nonfinite encoded JSON, portable L15 domain violation
or any invalid accepted envelope fails the entire report, no partial output.

From verified source ZIP root:

    python -I -B portable_lattice/l15/source-bound-joint/source_bound.py < portable_lattice/l15/source-bound-joint/example.json
    python -I -B portable_lattice/l15/source-bound-joint/test_source_bound.py -v

Request exact before_resume, after_resume (actual L16-B resume envelopes
including operation:"resume"), document_field literal UTF-8 key <=128 bytes,
parent_path exact tagged paths, child_contracts exact 1..8 L15-B contracts,
witness_subset exactly keys (unique nonempty subset of declared contract
keys) and mode (present, nonnull, conform). Each resume requires a real
supplied checkpoint, prefix bytes again, suffix bytes, complete length and
digests; no recovery of missing bytes, persistence, transport service or
authentication. Explicit synthetic input only. Parent path may select
document roots, objects or wildcard/index paths and literal keys;
encoded JSON doc may itself be object/array/scalar/null, but only actual
eligible object parents enter nested joint-support denominator.

Actual fixed L16-B rehash/resume scans supplied bytes and validates prefix
checkpoint/chunk sequence, exact bounds, lengths and digests. Reconstruct
only those verified supplied chunks under this wrapper cap. Actual original
monolithic L16 quarantine independently classifies whole source. Rebuild
exact LF physical lines (CRLF and final unterminated line retained, no
invented empty terminal line), one-based physical ordinal, byte offset,
length and SHA-256. Cross-check every accepted/rejected status/reason and
complete physical line inventory with actual resumed receipt; counts and
whole-source digest conserved. Independently decode the physical accepted
record and compare canonical exact scalar envelope to the monolithic
accepted result before parsing the one caller-selected field. Selected
encoded text is parsed strictly preserving bool/int/real distinctions,
finite reals, portable integers and literal typed paths, then actual L15-B
validates all nested values, including unselected branches.

All accepted physical lines map exactly once to ordered accepted document
ordinal (one-based) and physical line SHA; include canonical nested
document SHA and accepted document list SHA. Rejected physical lines
separate (reason, ordinal, SHA), never phantom missing parents or nested
documents. Outer rejected source can still have valid accepted-instance
analysis; zero accepted documents => no eligible denominator, not source-
wide emptiness or absence. Actual L15-B result includes every subset and
minimal observed joint incompatibility frontier, with independent parent
and document denominators. This wrapper independently walks all actual
eligible parents and compares selected subset's present/nonnull/conform
counts at parent and document levels, not pooled masks; first up to eight
qualifying physical-document witnesses in original physical order carry
accepted ordinal, physical line/hash, document hash, eligible parent
count and qualifying parent count. Complete witness counts and omitted
counts exact; no raw selected records or other raw values emitted.
Full L15-B report and hashes of actual resume, monolithic and nested CLI
stdout included. Labels and digests still potentially sensitive, not
privacy or authenticity proof. No inferred identities/schema, source truth,
completeness, actual storage persistence or registry/native/browser/deploy.

Exact falsifier: both source sides have three physical lines, two accepted,
one rejected. Before first encoded object contains {}, ab, ac, bc; second
has no eligible parents. After first contains a, b, c, abc; second contains
one eligible empty parent. Before rejected blank line; after rejected direct
nested scalar-envelope violation. Parent denominator 4→5, all-three joint
present support 0→1, identical source physical/accepted counts. The
qualifying after document is physical line1 and exact untouched SHA.
Both CRLF seam checkpoint and final unterminated line are genuine.

Caps: each supplied source <=256KiB (combined actual L15 domain may impose
stricter canonical bound), 256 physical lines per side, 2MiB raw/canonical
wrapper, 4MiB output, 30-second fixed producer deadlines, inherited exact
L16 32KiB record and 64KiB physical line, L15 24 nested depth/20k combined
nodes/4096 paths/128-byte keys/4096-byte text/1000 array items/portable
integer and 512-character finite real limits. Strict wrapper integer-only
metadata with lexical -0, duplicate keys, malformed UTF-8, excessive caps
refused. Inner encoded JSON retains ordinary real tokens (and canonical
root numeric semantics). Out-of-domain fails closed exit 2 sanitized stderr
JSON, no stdout.

Six fixed reviewed exact paths, size/SHA/Git pins: all bounded read and
preflight before either producer activated. Only those verified same bytes
staged to a private temporary directory; literal fixed local -I -B CLI
argv sanitized environment. Nested original resume and joint support
implement own pin gates. Trusted host/interpreter/stdlib required, not a
sandbox. No input-selected executable source, arbitrary dispatch, provider,
install, deployment. All originals embedded in archive only, no loose
original changes.

11 test methods; 12 independently seeded physical line/typed nested support
oracle cases. Tests compare every subset's counts to direct independent
recursive calculation, actual separate CLI hashes, exact physical ordinal
and digest, mixed/all-rejected, invalid accepted encoded documents,
null/scalars/typed path, no payload echo and first-eight witness cap,
tampered checkpoint/chunks, six benign same-length changed and missing
source refusals, wire/line limits, literal CRLF/final nonterminated.
Generated controls not extra methods. No browser/device or live claim.
