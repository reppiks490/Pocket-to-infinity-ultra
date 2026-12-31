# Lattice L01 — observed dataset schema drift

Compare two versions of a JSON record dataset **offline**. Unlike a
rectangular-table profile or categorical distribution comparison, this
reports which literal field names appear/disappear, observed scalar types,
missing keys, explicit nulls, and changes in absence/null rates across
unequal-sized snapshots. Useful before changing a downstream import,
mapping, or data contract. All sample data here is synthetic.

## Run

Requires Python 3.10+ (verified on 3.12.16 in this checkpoint), no dependencies,
network, installations, accounts, connectors, or writes to input files.

From this folder:

```sh
python3 -I -B schema_drift.py < example.json
python3 -B -m unittest -v test_schema_drift
sha256sum -c SHA256SUMS
```

The output is deterministic, ASCII-escaped JSON. Compare it with
`example.expected.json` (same serialization). The input is exactly one
strict UTF-8 JSON object with keys `before` and `after`, each an array
of JSON objects. CLI reads stdin only; exit 0 on success, 2 with a static
descriptive error and no JSON output on bad input. Direct Python API
`compare(before, after)` accepts exact built-in list/dict/scalar types.

### Result contract

- `comparison_available` is false when either snapshot has zero rows.
  A nonempty snapshot can still be profiled in isolation.
- Every literal key observed in either snapshot has a sorted report entry.
  `present + absent == rows`; `null + sum(types.values()) == present`.
- `types` counts non-null boolean, integer, real, and string separately.
  JSON lexical numbers parsed as float (including `1.0` or exponent form)
  are real, while integer tokens are integer. Boolean never counts
  as integer. Values are not included in the report.
- `required_observed` means key presence in **every observed row**, not
  that a field is non-null or mandatory in the source contract; null if
  the sample has no rows.
- `presence_change`: introduced, removed, observed_on_both_sides, or
  uncomparable_empty_snapshot. Types added/removed describe observed
  non-null types only; empty snapshots yield no type changes.
- Absence/null-rate denominators are **all rows**, not just present
  rows. Comparisons use exact integer cross-products, not rounded floats.
- No row matching, identifier inference, field renaming, value drift
  distribution, nested traversal, schema inference, coercion, imputation,
  validation of a declared schema, or compatibility certification.
  A newly observed type may reflect sampling rather than a real contract
  change; confirm with the data owner before a migration.

### Bounds and limitations

CLI cap 1 MiB UTF-8 input; each snapshot at most 1,000 records; at most
128 unique fields over both snapshots, keys at most 128 UTF-8 bytes,
text values at most 4,096 UTF-8 bytes; integers limited to
±(2^53−1) for portable representation; real values must be finite.
Floats are used only to classify JSON numeric tokens, not calculate
statistics. Empty string keys/values are literal and valid. Duplicate keys,
malformed JSON, invalid Unicode scalars, nested values and unsupported
types refuse. Direct API applies record/field/value limits, not a
serialized byte limit (no serialization occurs). Field names are included;
use only authorized data and avoid public sharing of sensitive field names.
The tool writes nothing except stdout/stderr. No live registry or Pocket
routing change was made; an integrator may review a later binding separately.

### Source and review

Original source authored for Pocket to Infinity, no copied or downloaded
third-party implementation, no new license grant; owner retains the
project's release and licensing decisions. Starting reference main:
`984c723f39c75d13384b725b7fa137ade50141d9`. Claim: issue #1 comment
8243034450. Distinct scope: existing `table.profile` profiles one rectangular
table, `config.json_profile` profiles one JSON value, and
`ultra.reconcile.drift` compares distributions of aligned string columns.
No changes to those implementations or shared manifests.
See `VERIFICATION.json` and `test-transcript.txt` for actual test receipts.
Next: shared integration lead independently review the exact source and
run the included tests before selecting integration. No deployment or
assertion of live route availability.
