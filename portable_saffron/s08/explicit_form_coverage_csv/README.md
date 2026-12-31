# Explicit form coverage typed CSV
Compose the pinned original S03 form audit with inert, fixed-order UTF-8/CRLF CSV. 13 columns, up to 3334 data rows (100 forms × 32 fields, plus row/field/summary/digest records). Each literal value is a canonical JSON string prefixed with `json:`, so absent, null, empty, false, zero, invalid types and input text remain distinguishable; raw text is never treated as a formula. The SHA-256 record covers the canonical audit JSON, not authenticity of inputs. Exact coverage fractions are strings, no rounding. Verify exact bytes against the original request; no accepting modified CSV as authoritative, no spreadsheet formula execution or Office/device claim.

`python3 -B form_csv.py < example.json > coverage.csv`
`python3 -B test_form_csv.py -v`

Only use synthetic or authorized non-sensitive inputs. Offline Python standard library; no external dependencies.
