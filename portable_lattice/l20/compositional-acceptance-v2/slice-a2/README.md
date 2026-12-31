# L20-V3-A2 — resumed byte custody → schema partition → contract → selective proof

Independent later fixed composed acceptance slice, **not** included in the
immutable original five-slice joined proof. Synthetic offline bounded
flat JSONL only, no source truth/inference, external provider, raw real-world
data access, registry, arbitrary execution, native/V12 held scope, deployment,
or spreadsheet activation.

Exact input JSON keys:
- resume: exact L16-V3-B resume request without operation
- partition: exact L01-V3-A partition proof envelope, policy accepted_only,
  before_base64 must be empty string, after_base64 exact supplied source
- contract: L13-V3-A explicit fields contract, unknown_fields must be reject
- accepted_sha256: caller exact canonical UTF-8 accepted record list digest
- range: either null for withheld data, or exact {start,end,expected_root,
  proof,header_tokens,selected_rows}. Chosen nonempty contiguous 0-based
  accepted-row range, caller independently pinned L14 root. Proof and
  selected/header tokens must be supplied exactly, not invented.

Stage gates:
1. Original L16 quarantine independently rederives accepted records and
   physical line ordinals, exact digests and statuses. Actual reviewed
   L16-V3-B rehashes supplied prefix, compares checkpoint before resumed
   suffix scan. Each declared chunk's decoded bytes checked against exact
   same raw source bytes from the partition envelope; all physical lines,
   length/offset/hash/status/reason, counts and whole source digest must
   agree with independent physical-LF reconstruction. Final unterminated
   and CRLF preserved; no persistence or missing-byte recovery claim.
2. Actual L01-V3-A verifies complete supplied-byte ordinal partition,
   every caller chunk receipt and monolithic schema equivalence. Empty
   before selected intentionally for this narrow slice; after must be
   exactly resumed bytes. No arbitrary partition claims or silently
   substituted receipt.
3. Actual L13 contract checker independently rederives accepted digest and
   row violations, and binds actual L01/L06 producer hashes. Separately
   execute actual original L06 profile on explicit contract field order
   and recompute absent/null/observed denominators independently. Compare
   L13 L01/L06 hashes with actual stages. Any quarantined line, invalid
   accepted row or zero accepted rows yields status withheld with reasons,
   requires range null, and emits no table/range result. Out-of-common-
   domain or malformed/forged inputs fail closed without partial output.
4. For all-conforming accepted rows only, exact literal L14 inert table
   columns line, line_sha256, then per declared field ordinal/name with
   labeled state and value columns. States ABSENT and NULL both carry
   null value but are distinct, BOOLEAN/INTEGER/REAL/STRING carry exact
   scalar. Field headers include index+state/value+literal name. Unknown
   fields rejected rather than dropped. Original L14 encoder/decode
   sidecar must reproduce full table, then reconstruct accepted records
   exactly, including type/signed real zero, physical ordinals/digests.
5. Compute actual L14 range commitment and exact canonical proof.
   Require caller-pinned root, supplied proof, header and selected token
   bytes all equal reconstructed exact table range; run actual proof
   verifier against caller root and independently rebuild selected
   typed rows from supplied tokens. Selection is accepted-row ordinal
   range [start,end), output exact physical line ordinals and hashes.
   No raw accepted rows, tokens, hidden rows, decoded values or full
   source echoed. Root/receipts bind supplied bytes only, not authenticity
   or confidentiality; digest guessing remains possible.

This uses all 11 exact reviewed source dependencies listed in
DEPENDENCY_PINS.json (each commit, blob, bytes and SHA independently
verified). Source code has literal path/size/SHA table; preflight every
dependency before activation, compile exact checked bytes only.
Fixed L01 legacy project imports map directly to verified in-memory
modules using a narrow import table; path side effect restored.
L16 resume and L14 range proof apply their own same-byte pins; L13 checker
independently checks its three exact original source files before loading.
No user-selected modules, runtime import search for project code or pyc
activation. Known harmless marker in disposable mismatched source refuses
before execution. This is pinned source custody, not a compromised-runtime
defense or third-party authentication.

Bounds: source <=256 KiB, 256 physical lines, <=8 declared fields,
4 MiB CLI wire/canonical API envelope, 1 MiB output. All inherited
limits (including L01/L06 integer safe range and L14 cell size) apply;
outside intersection refuses, never truncate. CLI metadata is bounded
integer tokens only, -0/real/exponent/nonfinite metadata refused,
duplicate keys and malformed UTF-8 refused. Actual JSONL scalar lexemes
are preserved encoded within supplied source chunks, not metadata.
Fixed stderr error/exit2, no partial stdout on refusal.

From extracted ZIP root:
```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B portable_lattice/l20/compositional-acceptance-v2/slice-a2/test_slice_a2.py
python3 -B portable_lattice/l20/compositional-acceptance-v2/slice-a2/slice_a2.py < portable_lattice/l20/compositional-acceptance-v2/slice-a2/example.positive.json
python3 -B portable_lattice/l20/compositional-acceptance-v2/slice-a2/slice_a2.py < portable_lattice/l20/compositional-acceptance-v2/slice-a2/example.withheld-contract.json
python3 -B portable_lattice/l20/compositional-acceptance-v2/slice-a2/slice_a2.py < portable_lattice/l20/compositional-acceptance-v2/slice-a2/example.withheld-quarantine.json
```
API audit(request). Positive: 3 accepted, no rejected/invalid, range [1,3)
physical lines 2,3, exact root
0729e95c9071023ec94e882aa0d3ddb3365c48377c4373e08cf808c769929792.
Withheld contract: one invalid accepted, no table/range. Withheld quarantine:
four lines, 3 accepted, one rejected, no table/range. Empty input withheld
in tests. All inputs synthetic. Independent full-tree token oracle and
three-state profile checks for 2 fixed positive + 30 seeded cases.
Coordination #1 comment 8253704037. Own new path
portable_lattice/l20/compositional-acceptance-v2/slice-a2/ only; exact
prior source dependencies included unmodified in standalone archive, not
loose publication or new unique-method credit.
