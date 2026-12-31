# Explicit form coverage literal workbook archive
Compose exact reviewed S03/S08 source and original fixed literal XLSX writer. The ZIP carries authoritative CSV/JSON, exact hashes, and contiguous workbooks of up to 127 data rows plus header (27 parts for 3334 maximum data rows, last 32). Values and Types sheets are literal text only. Fractions, JSON prefixes, literal state labels and counts are not formulas. No recalculation or external links. A cell exceeding the pinned writer's 256-character bound or ambiguous Excel escape syntax refuses the entire workbook request; direct CSV and JSON remain separately available for inputs within their own bounds. No silent truncation.

`python3 -B form_xlsx.py < example.json > workbooks.zip`
`python3 -B test_form_xlsx.py -v`
 
Tests inspect complete XML grids, manifest and ZIP CRC, not actual Office application import or native Pocket. Only synthetic or authorized non-sensitive data. Python standard library.
