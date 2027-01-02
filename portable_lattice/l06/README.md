# Lattice L06 — observed missingness and co-occurrence

Profile explicitly ordered columns of a flat JSON-record dataset and
preserve the difference between absent key, explicit null, and observed
value (including zero, false and empty string). Count exact row state
patterns and the 3×3 state contingency matrix for every unordered column
pair. Useful for validating import conventions, selecting data-cleaning
work, and identifying co-occurring unobserved fields without guessing why
data is missing. Committed examples are synthetic.

Requires Python 3.10+ (verified here on 3.12.16), no dependencies, network,
installations, accounts, connector, or changes to caller files.

```sh
python3 -I -B missingness.py < example.json
python3 -B -m unittest -v test_missingness
sha256sum -c SHA256SUMS
```

Direct API: `report(rows, columns)`. CLI reads one strict UTF-8 JSON
object with exactly `rows` (array of JSON objects) and `columns` (list
of 1–32 distinct literal field names). Result is deterministic JSON, exit
0; invalid input exits 2 with static error on stderr and no partial stdout.

## Explicit output

- `columns`: caller's literal ordered selection. Each field is classified
  `MISSING` (key absent), `NULL` (key present, value null), or
  `OBSERVED` (all other valid scalar values). No type coercion or truthiness.
- `column_counts` in column order: `absent`, `null`, `observed`,
  `unobserved` (= absent + null), `denominator` (= all rows). Empty
  rows dataset gives counters and denominators of zero; no division by zero.
- `patterns`: exact ordered state vectors grouped by multiplicity, sorted
  lexicographically by their state strings. Sum of counts = row_count.
- `pairs`: one entry for each i<j column pair, with named left/right and
  denominator all rows. `states` is the 3×3 matrix (outer left-state key,
  inner right-state key), including zeros. Matrix margins agree exactly
  with the per-column counters and total equals pair denominator.
- `joint_missing`: both sides unobserved, regardless of absence/null.
  `joint_missing_breakdown`: exact absent_absent, absent_null,
  null_absent, null_null counts, directional in pair left/right order.
  `exactly_one_missing`: one unobserved, one observed. `both_observed`:
  both observed. These three sum to denominator. `either_missing` =
  joint_missing + exactly_one_missing.
- All outputs are counts and explicit denominators, not floating rates.
  No attribution of causes, missing-at-random tests, statistical
  significance, imputation, anomaly inference, type validation beyond
  bounded scalar acceptance, or claims about a source beyond supplied data.
  `observation_only: true` marks this distinction.

## Limits and safety

CLI input at most 1MiB; direct API caps compact canonical row bytes at
1MiB. Max 1,000 rows, 32 selected columns, 128 distinct field names
including selected and all observed keys; names at most 128 UTF-8 bytes;
text values at most 4,096 UTF-8 bytes; integers ±(2^53−1), finite reals only.
All row fields validated even if unselected. Duplicate object keys,
nested values, missing envelope keys, unexpected envelope keys, invalid
Unicode, malformed or nonfinite JSON, and unsupported values refuse.
Literal strings (including "NaN", blank, whitespace) are observed values.
Only chosen field names and state counts are emitted; no row values or
unselected field names. Aggregates and selected field names may still
be sensitive; never publicly share confidential reports.

New project-specific implementation, no copied third-party code, external
dependency or license grant. Owner's release/licensing decisions govern.
Starting main `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`, claim #1
comment 8243568414. Distinct from Saffron #81's missingness truth-table
verification fixture and single-table summary; this is executable grouped
patterns and pairwise co-occurrence reporting. No shared registry, live
site or deployment changes. Next: integration lead independently review
and replay exact source before adding a route. See VERIFICATION.json and
test transcript.
