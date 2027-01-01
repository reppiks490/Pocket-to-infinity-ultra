# Abstract percentage label and partition compatibility toolkit

Check 1–64 synthetic non-sensitive abstract disjoint exhaustive category percentage labels against a known denominator. Compute exact possible integer bounds and compatibility, not actual count recovery or individual inference. Missing labels leave full compatibility unknown; no imputation. Independent display rounding audit, typed CSV, literal workbook and static HTML/SVG. No financial, physical, navigation, real-population or predictive inference.

Offline Python 3 standard library:
- python3 -B -m unittest -v
- python3 -B count_partition.py < count-partition-example.json
- python3 -B count_label.py < count-label-example.json
- python3 -B sparse_count.py < example.json
- python3 -B count_csv.py < example.json > report.csv
- python3 -B count_xlsx.py < example.json > workbooks.zip
- python3 -B count_report.py < example.json > report.html
- python3 -B count_svg.py < example.json > report.svg
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py example.html example.svg
- Optional Node 24.24.0: python3 -B node_compare.py (independent integer subset)

SOURCE_PINS.json and SHA256SUMS preserve exact reviewed source and original synthetic examples; no new license grant. Clean scratch proof only, not installed Pocket, Office, browser/mobile/accessibility or deployment.
