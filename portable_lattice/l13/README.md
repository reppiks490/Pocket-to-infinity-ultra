# Pocket Lattice L13 — accessible static data dictionary

Original offline standard-library Python 3.10+ renderer. Combines explicitly
declared field contracts with one snapshot's L06 `column_counts` projection.
No schema inference, source validation, provider access, writes, HTML execution,
registry dispatch, network, or dependencies.

```sh
python3 -I -B dictionary_renderer.py < example.json
python3 -B -m unittest -v test_dictionary_renderer
sha256sum -c SHA256SUMS
```

API: `render(fields, column_counts)` returns the same report except that the
CLI additionally hashes the exact request bytes. The strict UTF-8 JSON
envelope contains exactly `fields` and `column_counts`, at most 256 KiB.
Fields: 1–128 distinct nonblank literal names, each object has `name`, `type`,
`description`, `required` (boolean), and optional `unit` (text). Names, type
labels and units ≤128 UTF-8 bytes; descriptions ≤4,096 bytes. Control and
format code points, invalid Unicode, line separators and tabs are refused.
Type labels are declarations, not verified against row values.

Supply exactly one L06 count object per field with `column`, `denominator`,
`absent`, `null`, `observed` and optional `unobserved`. Counts are integers
0–1,000,000,000 (not booleans). Denominator = absent + null + observed;
unobserved if supplied = absent + null. All denominators equal for one
snapshot. Metadata order controls presentation; count object order does
not. Duplicate field names, duplicate count columns, unmatched names,
duplicate JSON keys, extra metadata and nonfinite/noninteger numbers refuse.
CLI errors: fixed JSON stderr, exit 2, no stdout.

Contract required is the caller's declaration. Observed required means
the key occurred in every row, including null values; observed non-null
means every row supplied a non-null value. Both observations are unknown
when denominator = 0 (never vacuously true). These do not establish a schema,
future requiredness, correct declared types, or source completeness.

Standalone HTML uses a language attribute, title and heading, table
caption, semantic thead/tbody and scoped column/row headers. User fields
are inserted only as escaped text, never active elements, attributes,
links, script or style. Tabular text has no embedded tabs/control lines from
user values. Values visible in receipt should inherit input sensitivity.
HTML and text SHA-256 hash UTF-8 output exactly (including final newline).
CLI request SHA-256 covers exact input bytes. No output file is created.
Tests independently parse adversarial escaped fields and accessibility
markup, check exact hashes, zero/null differentiation, count conservation,
and reject 21 malformed CLI requests.
