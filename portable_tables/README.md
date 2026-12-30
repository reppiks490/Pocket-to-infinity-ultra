# Six bounded offline table operations

First-party data-only methods for nonpersonal inventory and general tabular data:
explicit typed CSV/TSV parsing, grouped numeric summaries, pivot with missing-cell
distinction, exact typed left join with unique right product keys, table profile,
and wide-to-long unpivot. No fuzzy or person matching, external calls, formula
evaluation, or arbitrary program dispatch. Text IDs preserve leading zeroes;
null, zero, empty text and false remain distinct. Floating-point summaries
are bounded numeric estimates; nonzero textual underflow is refused.

The fixed native CLI validates UTF-8, duplicate decoded JSON keys and bounded
input before executing only these six explicit methods. The unified local MCP
also verifies exact package source pins. Numeric cells and output expansions have
explicit limits.

```sh
node --disable-proto=throw --max-old-space-size=256 portable_tables/verify_table_ops.mjs --cli
node --disable-proto=throw --max-old-space-size=256 portable_tables/verify_table_ops.mjs --unified
python -I -B portable_tables/verify_table_transport.py
```

The transport fixture chains typed synthetic CSV through exact product joins,
group, pivot, profile and reshape into an actual workbook and validates its
cells via independent openpyxl and the existing MCP workbook reader. No real
records, spending or host permission changes.
