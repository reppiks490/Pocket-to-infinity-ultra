# Saffron S09 — typed date coverage CSV reconstruction

The inverse of S08's fixed coverage CSV. Import exactly the five ordered fields and reconstruct the original S06 typed JSON receipt: canonical positive integer day counts, string-list active IDs, dates, contiguous nonduplicate segments, aggregate covered/uncovered/overlap days. Verify a uniform source-input digest label without claiming that a CSV edit authenticates the original input. The caller can inspect and edit ordinary CSV fields as data; no formulas are evaluated and JSON list values are inert. Reject wrong header/order, malformed cell types, duplicate IDs, mixed digests, row lengths, duration/continuity errors, and invalid UTF-8. Limit 262144 bytes, 129 segments, 64 active IDs, 3660 days.

```sh
python3 coverage_import.py < example-input.csv
python3 -m unittest -v test_import.py
```

Example is exact S08 #391 CSV (head 58ea95902739390b0bbc2acfbcc325ce1ee2631c; 64f2563c07d84a12def6f728d3275aa98d70cbef487183a0452d8c5b70cf1b89), reconstructed bytes equal original actual S06 #389 JSON. This is a typed inverse for a specific schema, not a general CSV importer, general signed-zero migration, spreadsheet application, or authentication system. CSV edits can change reconstructed totals; carried digest is unverified lineage, not a signature. Refusals emit no stdout and exit 2.

Python 3.12.16: eight actual subprocess tests after initial red missing script, including quotes, CRLF, Unicode and formula-looking inert list data, ordered header, digest drift, invalid JSON list type, duration/gap, canonical count and extra columns. Exact sample reconstruction; no native Pocket activation/deployment or full project tests.
