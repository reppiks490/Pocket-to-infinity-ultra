# Exact abstract rounded-total compatibility toolkit

Given independent rounded scalar labels and a displayed total, find exact attainable sum and exact intersection with the reported total interval. Preserve open/closed endpoints, separately report missingness, never infer actual values. Up to 64 labels; incomplete observed subtotal is not a complete total. Independent display rounding audit, typed CSV, literal workbook and static HTML/SVG. No financial, physical, navigation, real-population or predictive inference.

Offline Python 3 standard library:
- python3 -B -m unittest -v
- python3 -B interval_sum.py < interval-sum-example.json
- python3 -B rounded_total.py < rounded-total-example.json
- python3 -B sparse_total.py < example.json
- python3 -B total_csv.py < example.json > report.csv
- python3 -B total_xlsx.py < example.json > workbooks.zip
- python3 -B total_report.py < example.json > report.html
- python3 -B total_svg.py < example.json > report.svg
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py example.html example.svg
- Optional Node 24.24.0: python3 -B node_compare.py (independent integer subset)

SOURCE_PINS.json and SHA256SUMS preserve exact reviewed source and original synthetic examples; no new license grant. Clean scratch proof only, not installed Pocket, Office, browser/mobile/accessibility or deployment.
