# Synthetic score coverage literal workbook archive
Exact corrected synthetic score audit and typed CSV in consecutive literal workbooks. Max520 data rows in five parts (127 rows max + header; last12). Authoritative CSV/JSON and manifest, literal Values and Types cells; no formulas, external links or actual Office import. Writer refuses any cell over 256 chars or ambiguous Excel escape. Exact aggregates obey the earlier 1000-digit limit independently; valid CSV/JSON may still exceed the stricter workbook writer limit; no silent truncation. No official grades, real gradebook or student records.

`python3 -B score_xlsx.py < example.json > workbooks.zip`
`python3 -B test_score_xlsx.py -v`

Python standard library; full XML and archive integrity verified, actual Office and native Pocket not verified.
