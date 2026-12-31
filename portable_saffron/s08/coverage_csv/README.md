# Saffron S08 — civil-date coverage CSV interchange

Turn the exact structured date coverage result from S06 #389 into a reversible UTF-8 CRLF CSV with fixed columns. Validate schema, half-open segment durations, contiguity, sorted unique IDs and summary counts before emitting a single CSV byte. Each row carries source input digest as a lineage label, not independently authenticated source identity. Active IDs are encoded as an inert JSON list inside the CSV field: preserves quotation, delimiters, CRLF, Unicode and empty lists without spreadsheet formula evaluation. Consumer can parse CSV then JSON-decode the IDs; do not execute or open arbitrary formula inputs.

```sh
python3 coverage_csv.py < example-input.json > example-output.csv
python3 -m unittest -v test_csv.py
```

Example-input.json is actual S06 #389 direct CLI output, head 5e3506a509d8cadae9a258ceee6567b8184d1625 SHA 0f65a78f4b88f5fd16658ca6ccd224aa7307faefabc4955c509190091fdc9263. CSV preserves exact segment rows and source digest. Output is limited to this schema, max input 262,144 bytes, up to 129 segments and 64 active IDs per segment; refuses malformed input, incorrect counts, gap and duplicate IDs with exit 2 and empty stdout. No spreadsheet UI, application/native integration, formula execution, or full Common CSV import support.

Python 3.12.16: eight actual CLI subprocess tests after initial red missing script. Positive exact CRLF + field roundtrip; refusals for wrong count, gap, duration, bad IDs, bool count, digest. User's normal CSV consumer can choose to parse fields as data.
