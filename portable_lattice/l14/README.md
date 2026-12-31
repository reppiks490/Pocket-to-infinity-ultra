# Pocket Lattice L14 — inert spreadsheet interchange

Offline Python 3.10+ standard-library encoding and exact checked decoding. It does not launch a spreadsheet, evaluate formulas, audit formula dependencies, or trust CSV quoting to prevent interpretation.

```sh
python3 inert_table.py < example.encode.json
python3 inert_table.py < example.decode.json
python3 -m unittest discover -v
sha256sum -c SHA256SUMS
```

API: `encode(table: dict) -> dict` accepts exact `headers` (nonempty list of distinct strings, empty header itself allowed) and `rows` (rectangular list of row lists). Cells are strings, null, booleans, bounded integers and finite binary64 floats. No nesting. Leading zeros, literal formula-looking strings, tabs, newline, embedded punctuation, Unicode, empty strings, null, true/false and distinctions among 1, 1.0 and "1" remain intact after decoding. Floating values represent binary64 values, not original JSON number spellings; negative IEEE zero preserved. Lone Unicode surrogates refused.

Every header and cell becomes `L14_` followed by unpadded base64url of canonical scalar JSON (ASCII, deterministic JSON); entire token begins with ASCII letter and contains only alphanumeric, underscore or hyphen. No raw formula initiators, delimiters, quotes, or control characters are placed in cells, and comma/LF delimiters are generated only by encoder. The CSV ends with LF, contains no quoted cells, and is inert **encoded transport**, not human-readable spreadsheet display. Do not manually edit it or save from a spreadsheet that rewrites the bytes, delimiters or tokens. Decoded strings remain untrusted and must not be pasted raw into interpreting environments.

Manifest contains schema marker, rows/columns, lower-case SHA-256 of exact ASCII transport bytes and of canonical complete typed table JSON. Canonical uses sorted keys, compact separators, ASCII escape sequences, finite binary64 repr and no newline. `decode(transport, manifest)` returns the table, refuses shape mismatch, changed digest, ambiguous alternate token encodings, noncanonical transport (including CRLF), invalid JSON or unknown manifest fields. Hashes verify consistency with a trusted retained sidecar, not authenticity; a party that modifies both payload and sidecar can produce a new matching receipt.

CLI exact JSON request `{"operation":"encode","table":{...}}` returns `{"transport":"...","manifest":{...}}`; `{"operation":"decode","transport":"...","manifest":{...}}` returns typed table. Successful exit 0; schema/limit/refusal yields stable error JSON and exit 2. Strict UTF-8, duplicate property refusal and finite numeric parsing.

Bounds: 64 columns, 1,000 rows, 2,048 UTF-8 bytes per text, 1,024-bit integer magnitude, 2 MiB canonical table budget, 4 MiB transport, 5 MiB CLI input. Package includes synthetic example, exact encoded and decoded CLI receipts and extraction-tested verification. No private content, no registry activity, no hosted execution.

