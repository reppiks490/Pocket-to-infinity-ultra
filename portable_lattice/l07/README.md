# Pocket Lattice L07 · Exact typed foreign-key integrity audit

Offline, deterministic diagnostics of declared parent and child composite-key integrity. Reports only row indexes, field positions and outcome classes, never joined payloads. No fuzzy joins, coercion, case folding, Unicode normalization, or automatic repair. No source provider, registry, network, or execution integration.

## Run

Python 3.9+ standard library.

```sh
python3 foreign_key_audit.py < example.json
python3 -m unittest -v
sha256sum -c SHA256SUMS
```

The CLI reads one exact UTF-8 JSON envelope with keys `parents`, `children`, `parent_keys`, and `child_keys`; successful reports are compact deterministic JSON plus newline on stdout. Invalid input exits 2, emits constant JSON error to stderr, and returns no partial stdout. Duplicate object keys, nonfinite numbers, nested or non-scalar record values, invalid Unicode, unexpected envelope fields and oversize values are refused.

Both tables are arrays of flat scalar JSON objects, max 10,000 rows per side, max 64 fields per record. Each ordered key list must contain 1–16 distinct nonblank strings and both must have the same arity. Field names ≤256 Unicode code points, scalar strings ≤4096 code points, integers ≤2^53−1 by absolute value. CLI input max 4 MiB. IDs and field names use literal code points. Number handling follows the Python standard-library JSON parser: integer and binary64 float are distinct types, finite floats compared by exact representation (including +0.0 vs −0.0); decimal lexeme identity is not preserved. Booleans are separate from integers, strings from numbers. Null is never a matchable key.

## API and receipt

`from foreign_key_audit import audit`; `audit(parents,children,parent_keys,child_keys)` returns:

- Parent and child outcomes in original input row-index order (zero based). Each row has exactly one outcome. Keys with absent fields receive `absent`, retaining both absent and null positions if mixed; otherwise a null key receives `null`. Field positions are zero based in the declared ordered key arrays.
- Valid fully specified parent keys are `unique` if one occurrence, `duplicate` if two or more occurrences. Duplicate groups contain deterministic group IDs ordered by first parent occurrence and exact participating parent indexes. An identical repeated parent row remains ambiguous; it is not silently deduplicated.
- Fully specified child keys are `valid` with unique parent index, `orphan` when no valid parent key exists, or `ambiguous` with duplicate-group ID. Child rows may independently repeat; each remains a separate row outcome. Ambiguous children never produce cross-products or select a winner. Groups are stored once; child outcomes refer to those groups by ID.
- Counts partition both sides: parent input = unique + duplicate + absent + null; child input = valid + orphan + ambiguous + absent + null.

The synthetic example yields one valid match, one ambiguous child, one orphan, one null, one absent; two parent rows share key 1 and remain ambiguous. Output does not certify external data truth, uniqueness beyond supplied tables, or relations not explicitly declared.

Source base `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`, coordination claim 8243568414. No repository modifications performed by this package.
