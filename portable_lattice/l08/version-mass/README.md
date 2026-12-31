# L08-V3-A — exact typed version mass relocation

Fixed offline synthetic comparison of two explicitly supplied, distinct
crosswalk versions over exactly the same caller-declared source and target
vocabularies. This is not L08-B's A→B→C composition or a data-provider
reconciliation. No inferred mapping, category equivalence, record identity,
population/source truth, completeness, or statistical weight.

Exact input object:
```json
{"source_vocab":["a","b"],"target_vocab":["x","y"],"before_version":"v1","after_version":"v2","cardinality":"one_to_one","edges":[{"source":"a","target":"x","version":"v1"},{"source":"b","target":"y","version":"v1"},{"source":"a","target":"y","version":"v2"},{"source":"b","target":"x","version":"v2"}],"counts":[{"category":"a","count":2},{"category":"b","count":3}]}
```
Each source category has exactly one explicit nonnegative integer count,
including zero; no missing, unknown, duplicate or null category, count or
inferred allocation. Counts 0..2^63-1; bool and real count tokens rejected
even if numerical value equals an integer. The source and target vocabularies
must be nonempty and typed-unique; both selected map versions explicitly
present with full source/target coverage, exact one-to-one or many-to-one
cardinality, no duplicate/conflicting/unknown edges. No third version.
Exact pinned L08 audited independently with each version selected; both
validity gates required before reconstructing explicit forward maps.
Stage audit SHA-256 receipts hash complete canonical pinned audit reports.

Category identity preserves original L08 semantics: boolean, integer,
finite binary64 real, and string are different types, integer magnitude up
to 2048 bits, UTF-8 strings up to 512 bytes, literal codepoint ordering, no
Unicode normalization. Real signed zeros normalize to one real zero,
separate from integer zero and boolean false. Output category tags put
integer values in exact decimal strings, real values as JSON numbers.
No null, nested category, nonfinite numeric values. Counts and area totals
are exact Python integers even above JSON safe-double range; a consumer
must preserve integer precision (no JS numeric portability claim).

For every source, allocate its same supplied count once under each valid
version. Stable mass means identical typed destination; moved mass means
different typed target, not change in source population or actual record
movement. Report per-source exact count and move status, sparse old→new
relocation matrix (including structurally present zero-mass cells), full
per-target before/after totals including zero, delta; total=stable+moved,
both marginals and matrix sum equal the explicitly supplied total and
target deltas sum zero. Structural before/after collision groups and
invertibility are based on all declared sources, even zero counts;
old-target splits and new-target mergers explicitly identify ambiguity in
aggregate relocation paths. A noninvertible map cannot reconstruct source
memberships/counts from aggregated target counts. No inferred inverse,
reassignment, migration, or deployment.

Bounds: 1 MiB CLI raw/canonical ASCII API input; 256 source categories and
256 target categories, 2048 edges, two versions only, per-count 2^63-1,
2 MiB output; original category and numeric lexical bounds also apply.
Strict UTF-8 JSON, duplicate-key and malformed/nonfinite refusal.
The original standalone L08 numeric-token cap is 620 characters: this CLI
uses its exact parser helpers. A 620-character finite real token succeeds,
621/623 refuse. Existing native v6 and v8 evidence documents the gap:
the native generic decoder accepts a 623-character finite real token
(1. plus 621 zeros), whereas standalone root returns invalid_number.
This original lexical discrepancy is preserved, not fixed, and no native
activation or parity claim is made. Programmatic API receives decoded
values, not original lexical tokens. No actual provider/registry,
arbitrary execution, native change, browser/device claim or external action.

Dependency integrity: literal sibling crosswalk.py, bounded read of
6324 bytes, size and SHA verified before compiling those exact same bytes,
no sys.path lookup or pyc. Changed/symlink/unavailable dependency refused
before load. Each input entry rechecks disk; harmless synthetic marker
refusal proves mismatch does not execute. This is pinned dependency custody,
not a claim to withstand a compromised interpreter or modified own code.

From extracted source ZIP root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l08/version-mass/test_version_mass.py
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l08/test_crosswalk.py
python3 -B portable_lattice/l08/version-mass/version_mass.py < portable_lattice/l08/version-mass/example.json
```
API reconcile(request), encode(value), parse(raw). Actual fixture distinguishes
bool/int/real/string categories, total 10, stable 5, moved 5; 4 relocation
cells including one zero-mass path, both structural maps noninvertible.
Typed bool/integer targets exchange 2 and 3 mass, real target keeps 5.

Exact #122 parent 7cb85d35e83a9af92d2fd02f94c556c6a9f60896,
observed main 2e89624e4866a340f5280d220dfc602ffef7d58e,
claim #1 comment 8253253520. Pinned original Git blob
a056da58b33ca8ba78f856244b30877be5b51a52; SHA256
c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee;
remote-readback ZIP
becb3e97706866644c23ca06058a9bffa77210a43aa712a3e5c65205b67f999b.
Original pinned source/tests/fixtures unchanged, included in standalone ZIP
only. New loose publication scope portable_lattice/l08/version-mass/ only.
