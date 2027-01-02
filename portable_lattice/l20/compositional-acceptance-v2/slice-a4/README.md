# L20-V3-A4 — exact named contract diagnostic cross-root selective comparison

Fixed synthetic offline composition of two actual L13-C diagnoses and actual
L14-A/B/E, distinct from A3 same-root proof-only union. Each side is a
separately supplied exact physical scalar JSONL source, explicit flat contract
and exact named rule list. Reconstruct fixed diagnostic table and caller
pinned root for each source; prove complete explicit query support at both
roots and compare only caller-supplied bijection of selected absolute indices.
No actual identity matching, hidden-row verification, raw value disclosures,
schema inference, migration, causal relationship, source truth, arbitrary
query expression, file modification, registry/native/deploy.

Input exactly {left,right,rule_names,pairs}. Each side exactly
{diagnosis,diagnosis_sha256,expected_root,ranges}. diagnosis original L13-C
request including original source/accepted byte and A receipt pins,
diagnosis_sha256 actual full canonical L13-C receipt (UTF8 compact sorted JSON,
no final LF). expected_root caller explicit distinct actual L14-A root
digest; ranges explicit canonical nonadjacent disjoint zero-based half-open
accepted-table index intervals, max16. Same exact literal name→field/reason/
observed-kind axes in both actual C sorted rule lists required (caller rule
list order irrelevant). A single explicit nonempty unique query rule-name
list ≤8, inclusive conjunction (other named and residual issues can also
occur). Each side must include the **entire** reconstructed support, not
a sample; no implicit pruning or source pairing.

Actual C separately recomputes full A/L01/L06/L16 receipts and exact source
and accepted pins. Independently original L16 quarantine and LF line
segmentation (CRLF/final unterminated exact), full all physical ordinal/hash
bindings and counts; independent all accepted-row issue sets, named bitmask
and residual class; compare every exact C class incl zero, named/residual
occurrences, first physical ordinal/hash witnesses, and actual selected
subset total incl residual split. No rejected row in table. Fixed four
columns physical_ordinal (1-based LF line number), line_sha256 (exact full
line hash), named_mask (integer, exact canonical C rule axis bit positions),
has_other_violations (Boolean). No arbitrary fields or raw records. Since
rejected lines do not create rows, accepted absolute index may differ from
physical ordinal. Original L14 exact inert encode/decode equality; actual A
commit root and dimensions match each caller pin. Actual B prove and verify
every complete selected range against that root.

pairs exactly original E list {left_index,right_index}, explicit complete
one-to-one bijection of BOTH selected sets, same positive count <=128.
No inferred pairing by content, ordinal, raw values or IDs. Duplicate,
missing, hidden, nonselected, same-root, differing rule-axis or empty/unequal
support refuses (no fabricated empty proof). E obtains only selected token
arrays, header, range proof and exact receipt pins, not full table/bundle.
Actual E separately verifies B both sides, header/root/count and exact
selected ordinal comparisons, returns hash-only report. Independently
reconcile E paired count, all cell equality and row equality counts, actual
root/header/receipt pins and content-only token row hashes for each explicit
pair. Four columns fixed same types, type changes impossible under this
fixed scope. No raw token, header, selected records or full proof payload
output, only source/accepted/rule/commitment/proof/receipt digests,
range metadata, counts and actual E hash-only output. Source composition
itself has locally supplied complete tables to construct commitments; it
does not compare hidden rows, and does not claim the caller lacks table
access. No claim of whole table equality even if all selected rows match.
Labels/hashes/ordinals can disclose information; synthetic only.

Fixture: left has quarantine gap, selected rows physical1/3 and accepted
index0/1, right selected physical1/3 and accepted index0/2. Caller explicitly
pairs index1→2 then0→0 (not inferred); one row unchanged, other auxiliary
mask/residual and line hash differ. Equal-selected companion has same
two selected diagnostics, different unselected raw source at third row
and distinct roots. E returns only selected equality and no hidden statement.

Bounds inherited actual L13-C/A/L16 supplied ≤2MiB each, ≤10000 physical
lines/1000 accepted, ≤8 named rules, original scalar limits; L14 1000
rows/16 ranges/320 frontier nodes and E ≤128 selected pairs/1MiB. Outer
raw and canonical ≤4MiB, output ≤1MiB incl LF, strict duplicate JSON keys/
UTF8 and scalar numeric syntax. Any malformed/digest/range/axis/selection/
pair/cap/source mismatch exit2 sanitized stderr/no stdout. No alternate
fallback or inference. Actual original C, E and pinned nested producer
calls only.

Exactly nine literal source sizes/SHA preflight before compiling held
C/E source bytes. Original C and E nested fixed loaders independently
check same original exact sources before activation; no caller-selected
imports, arbitrary dispatch, cached bytecode, network or installation.
Trusted runtime/stdlib/OS required, not hostile environment defense.
Package only exact nine runtime source files and own source/tests/fixtures/
manifest/readme/checksums, no unrelated tree, no upstream test archives,
no V12 or held L13-E dependency.

11 new methods, 25 seeded independent full table and commitment/explicit
pair count oracles using literal Merkle hash grammar, complete query
conjunction, quarantine positions, hidden equal selection, 128/+1 max
pairs, 17-range refusal, axis/refusal/empty/unequal/same-root/unselected
pair, nine benign dependency marker controls. Test-first missing module
red. Two fixed actual CLI exact fixtures. Actual pinned C/A/B/E invoked
inside tests; no repeated upstream test count. Claim #1 8257157405,
#150 exact parent 8832ddb0fa11be0a032e6f6c39cedb6029b54ea3, L14-E
#141 2da9cabf513cfdfb58e3bdb6031e2a3eaef54fee.

From fresh extraction:
```sh
sha256sum -c portable_lattice/l20/compositional-acceptance-v2/slice-a4/SHA256SUMS
python -B portable_lattice/l20/compositional-acceptance-v2/slice-a4/test_a4.py
for x in changed equal-selection; do
 python -I -B portable_lattice/l20/compositional-acceptance-v2/slice-a4/slice_a4.py < "portable_lattice/l20/compositional-acceptance-v2/slice-a4/example.$x.json" | cmp - "portable_lattice/l20/compositional-acceptance-v2/slice-a4/example.$x.expected.json"
done
```
