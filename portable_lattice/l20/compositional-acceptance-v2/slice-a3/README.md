# L20-V3-A3 — named contract diagnosis to diagnostic proof-only union

Fixed source-bound offline synthetic composition, distinct from A2
resumed-byte→flat contract→single range. Actual exact L13-C recomputes
named-rule same-row diagnosis from the same supplied scalar JSONL and
contract; independently reconstruct every accepted physical row's full
issue class (including residual issues), and verify two explicit
caller named-rule subset queries as complete membership selections in
a locally generated diagnostic-only inert table. Actual L14-A content
commitment must equal the caller's pinned root; actual L14-B proves and
verifies each declared range set; actual L14-C merges the independently
verified proofs with no hidden table bundle passed to C. No arbitrary
rule expressions, raw data output, repair, inference, source authenticity,
registry/native, host, training or deployment.

Exact input keys diagnosis_request (original L13-C byte/accepted/contract
receipt digests and literal named rules), diagnosis_receipt_sha256 (SHA256
of UTF8 sorted-key compact actual C output without LF, ensure_ascii false),
left_query/right_query each exactly {rule_names,ranges}, expected_root
(caller pinned exact L14 content commitment hex SHA). Each query is a
nonempty distinct set of explicitly named valid rules, ≤8, names unique.
Queries both inclusive conjunctions: every named rule on a row, other
matching rules and residual issues may also occur. Query names may be
permuted; same two sets or invalid/repeated/unknown names refuse. No automatic
rule choice or subset pruning. Original C diagnosis includes only first
physical ordinal/hash witness per exact class, so it is not used as a
complete membership list.

Actual L13-C and its actual A/ L01, L06, L16 calls validate exact source,
accepted-record identity, source contract and complete diagnosis. Re-run
exact original L16 quarantine on supplied bytes; independently walk
physical LF segmentation, hash every accepted and rejected line, verify
all ordinals/hashes and accepted/rejected counts. Only actual accepted
rows in ascending physical ordinal participate. Independently evaluate
full explicit field issue set and named mask/residual membership,
all 2^(rules)*2 exact class rows including zero/first witness and
named/residual occurrence counts must match actual C complete class table.
Both queried inclusive support counts must equal the reconstructed rows
and actual C subset-support counts. No rejected records treated as accepted
or field classifications. Conforming/invalid distinction is supplied
contract evidence only.

Diagnostic table has exactly four fixed columns physical_ordinal
(positive original 1-based physical LF line index), line_sha256
(exact source line digest, including terminator when present),
left_support/right_support (JSON booleans). There is no raw row value,
raw JSONL, arbitrary source field/table input, or formula evaluation
in diagnostic columns. Table rows are all accepted rows, so zero-based
table index differs from physical ordinal when quarantine creates gaps.
Original L14 encode/decode and exact canonical table equality checked;
actual L14-A commit root reconstructed from this table, separately
required equal to caller expected_root. Root equality is not externally
authenticated authorship or source truth; both may be supplied from the
same source. Table/transport digests and physical ordinal selection digest
lists are reproducibility evidence, not privacy-preserving or proof of
external identity.

Ranges are explicit caller declarations of canonical disjoint nonadjacent
zero-based half-open accepted-table index intervals {start,end}, at most
16 per side or union, and must equal complete reconstructed query
membership ranges, including exact scalar types. Not a partial sample.
An out-of-range, reordered, overlapping, adjacent, empty nonempty-support,
subset-only or over-cap selection refuses. No inferred or preferred
selection. Actual B prove+verify both on locally constructed bundle and
pinned root, then C.reconcile receives only required header, proof and
selected token rows for each side, not table/full hidden rows; it
independently re-verifies parents and union. Check original positional
overlap, union counts, canonical union ranges and actual additional B
verification of union, proof and verification digests. Return actual
hash-only union proof (root/header/ranges/sibling hashes) and parent
receipt digests and counts, no raw values, raw tokens, selected token
rows, whole table or rejected line data; output may contain source hashes.
A3 proves local construction from provided bytes but C is still
proof-only reconciliation, not a claim the composing caller lacks table
access. No generic whole-table or host proof.

Valid nonempty diagnostic table with either complete query support empty
produces status withheld_empty_support, exact counts/digests/ranges and
verified root/diagnosis, no B or C call and null proof/receipt fields;
original B cannot create empty membership for a nonempty table. This is
not an error or a claim zero overlap membership was proved. Actual empty
table with both ranges empty is separately supported and executes actual B
and C zero-membership proof verification, status verified_empty_table.
Over-cap side/union ranges always refuse rather than truncate.

Positive fixture: 6 physical lines, 5 accepted, rejected physical ordinal2.
Left selector required a absent (2), right b null disallowed (2), overlap1,
union3 accepted indices 0,1,2 → original physical ordinals 1,3,4.
Actual union range [0,3), caller root
6a5af544ac94ed4249645b9c9b5ae009932e5625f9258fcdb4079c878710e5d0,
union SHA819e48dfc311c30f996bf430ba325db5c85bfbfc0c806181d535b33d465fc99d.
Held fixture one accepted row, left1/right0 and null proof. Empty fixture
zero rows, both proofs actually verified. No extra product-method credit
for repeated upstream calls.

Bounds: original exact L13-C/A/L16 ≤2MiB raw supplied bytes, ≤10000 physical
lines, ≤1000 accepted scalar records, ≤8 named rules, ≤32 declared fields,
original scalar limits; L14 table row max1000, four fixed columns. Outer
strict UTF8 duplicate-key refusal, original L01 finite scalar numeric
parser, 4MiB raw request and 1MiB output inclusive LF, exact L14 B/C 16
range/320 frontier sibling limits; original upstream caps as applicable.
Invalid request, digest, range, schema or dependency drift fail closed
exit2 fixed stderr/no stdout. Valid held/empty receipts exit0. Synthetic
non-sensitive only, identifiers/hashes may be sensitive. No full repo suite
or production integration claim.

## Exact source closure

Claim #1 8255446971, observed main 0bcc074ff0f2324b7a62b0a78949816978a2679d,
#150 exact parent cf61be0a6a9beef863431b92d44330249a9e4fdb.
L13-C #136 exact b4c6697f998796a501eaa84d6a2c446dc2b24c3b, diagnosis blob
4b8a889de90b7029c60fc75e2339c20157bb6210, original immutable verified
ZIP SHA0a3987bd1f72f98b09d74b43531bdc337b517eece38ce6e19390dce37804a466.
L14-C #141 exact 614f3a2aeec4cf01ac70ccae0a5e92c881d2ef52, proof union
blob5c737ae5e44c9646381ab0de8f40da89d1a17afc, B multi-range blob
f4738b855535ee4cedabb9aaf1bcb6693f5df456, original immutable verified ZIP
SHAb7f54990354e38c1a85afdb6c6c614b092203074f77500f169b4b11b1768797c.
Nine literal source lengths/SHA pinned in PINS, all checked before any
project activation. Compile same verified L13 diagnosis and L14 C
buffers; nested existing fixed loaders independently verify and compile
actual pinned original source dependencies. No arbitrary imports via
caller, unverified package search, caches or mutable pin manifest.
Trusted entrypoint/interpreter/stdlib/OS required; not sandboxing. Exact
unchanged dependencies embedded only in source ZIP; no loose overwrite.

Eight actual test methods, 25 independent seeded physical masks/query/
union and exact Merkle commitment controls via independently implemented
literal hash grammar, overlap, quarantine and residual issue cases,
explicit multiple inclusive rules, query order, root/digest/range refusal,
side and union 17-fragment refusal, actual 1000 accepted row boundary,
4MiB/+1 transport, nine benign dependency tamper markers refused, genuine
held and empty proof, positive exact fixture. First red before CLI present;
initial fixed source root path one-parent error identified by exact pin
readback, corrected before green; no bypass. Three exact fixture CLI
replays from clean extraction:

    sha256sum -c SHA256SUMS
    P=portable_lattice/l20/compositional-acceptance-v2/slice-a3
    for n in positive held empty; do python3 -I -B "$P/slice_a3.py" < "$P/example.$n.json" | cmp - "$P/example.$n.expected.json"; done
    (cd "$P" && python3 -B -m unittest -v test_a3.py)
