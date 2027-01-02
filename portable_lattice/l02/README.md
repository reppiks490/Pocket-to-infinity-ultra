# Lattice L02 — exact typed keyed multiset delta

Compare two versions of a flat JSON record dataset offline, keyed by an
ordered list of literal scalar fields. Count identical rows once per matching
occurrence; enumerate residual rows and their multiplicities. A group with
exactly one record on each side can report explicit field-level changes.
If either side originally contains duplicates, residuals **never** get
paired or interpreted as updates, even if one unmatched row survives on each
side. This is useful for reconciling duplicate-preserving imports, tracking
repeat rows, and assessing migration impact without inventing identity.

Requires Python 3.10+ (verified here on 3.12.16), no dependencies,
installations, connector, network, or filesystem writes to caller inputs.

```sh
python3 -I -B multiset_delta.py < example.json
python3 -B -m unittest -v test_multiset_delta
sha256sum -c SHA256SUMS
```

CLI reads one strict UTF-8 JSON object with precisely `before`, `after`,
`key_fields`. Before/after must be arrays of objects. Key fields must be
a list of 1–8 distinct literal field names; each row must have each key and
every key value must be non-null. Exit 0 produces deterministic JSON;
exit 2 emits a static input error to stderr and no partial stdout.
Direct API: `compare(before, after, key_fields)`.

## Output contract

- `rows_before`, `rows_after`, `unchanged_rows`, `removed_rows`,
  `added_rows`, `duplicate_key_groups`, `unique_changed_groups`.
  Both conservation equations hold: unchanged + removed = before;
  unchanged + added = after. Each changed unique record counts one removed
  row and one added row; these are residual counts, not counts of entities
  deleted or created.
- `groups`: every observed exact ordered composite key and status:
  `added_key`, `removed_key`, `unique_unchanged`, `unique_changed`,
  `duplicate_unchanged`, or `duplicate_delta`. Count fields show the
  original group cardinalities and matched exact-row multiplicity.
  Duplicate status takes precedence even if one side is absent.
- `before_residual` and `after_residual`: exact unmatched records with
  counts; duplicates are represented once with multiplicity, not discarded.
- `changes`: nonempty only for unique_changed; list of sorted field names,
  explicit before_present and after_present flags; the relevant value is
  included only when present, so explicit null and absent remain distinct.
- JSON canonical serialization after strict parsing determines equality.
  Booleans, integer, real, and text remain distinct (true ≠ 1 ≠ 1.0 ≠ "1").
  Unicode is literal, no normalization; signed floating zero is distinct.
  Numeric tokens parsed to the same finite binary float compare equal:
  mathematical decimal text or original JSON lexeme preservation is not
  provided. Exact-decimal applications should pass literal text fields.
  Key/row ordering is lexicographic canonical JSON text, not numerical
  or original row order. Fields inside changes sort by literal name.
- No fuzzy matching or row correspondence inside duplicate groups.
  No key inference, sequence ordering, three-way merge, category statistics,
  nested traversal, semantic equivalence, or claim of real-world identity.

## Limits and privacy

CLI input at most 1 MiB; each side at most 1,000 records; combined
maximum 128 distinct fields; field names at most 128 UTF-8 bytes, text
4,096 UTF-8 bytes, integers ±(2^53−1), finite reals only. Direct API also
caps total compact canonical row UTF-8 bytes at 1 MiB. Nested values,
missing/null keys, duplicates within one JSON object, invalid Unicode,
unexpected transport keys, malformed JSON, and unsupported scalars refuse.
The report intentionally includes key and residual record values, and
unique change values; use only authorized data and sanitize before sharing.
All committed examples/tests are synthetic. No private material, provider
calls, registry modification, live route binding, or deployment.

Original new project source, no copied third-party implementation or
dependency. Project owner's existing release/licensing decisions govern.
Starting main `08d67290dc94f24588be48dc78b81c23e1026618`, claim in #1
comment 8243325298. Existing reconcile drift compares categorical
distributions, merge is a three-way edit operation, and table.join_exact
requires unique right rows. This is independent exact multiset
reconciliation with duplicate residuals, not a join or a rewrite.
Next: shared integration lead independently review and run tests before
considering entrypoint binding. See VERIFICATION.json and test transcript.
