# Literal paired-unit coverage workbook bundle
Exact #643 typed CSV and #640 coverage JSON. Numbered literal text grid and type sheet, twelve columns, max527 data rows, up to five parts (127 data rows plus header). Rational values and null/zero remain typed literal text. Original CSV and JSON are authoritative; ambiguous Excel escape sequences refused, no formula evaluation or native import. All example data synthetic. No spreadsheet application rendering or installed host claim.
Run python3 -m unittest test_unit_xlsx.py; python3 unit_xlsx.py < example.json > example-workbooks.zip.
