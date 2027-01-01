# Saffron Exact Abstract Mass Reference Toolkit
Original standalone educational numerical tool for synthetic nonnegative rational 1–8 by 1–8 mass tables. Computes exact row/column totals, descriptive product-of-marginals reference, signed differences and normalized half-L1 discrepancy. Zero total or missing cells never produce a fabricated reference. Independent decimal display with reconciliation, observed versus complete scope, literal typed CSV, workbook, passive HTML and coverage SVG. No statistical inference, population/causality claim, personal profiling, consequential or physical use.
Open example.html and example.svg locally. Sample-workbook.zip contains literal workbook and source data. Edit copies of examples. Python 3.12+ standard library; Node 24 for independent oracle.
- `python3 -B mass_reference.py < mass-example.json`
- `python3 -B mass_display.py < display-example.json`
- `python3 -B sparse_mass.py < example.json`
- `python3 -B mass_csv.py < example.json > report.csv`
- `python3 -B mass_xlsx.py < example.json > report.zip`
- `python3 -B mass_report.py < example.json > report.html`
- `python3 -B mass_svg.py < example.json > report.svg`
- `python3 -B -m unittest -v`
- `python3 -B oracle.py`, `python3 -B grid.py`, `python3 -B contrast.py example.html example.svg`, `python3 -B node_compare.py`
Source manifest pins exact Git objects in David's project. Original Saffron review candidates; private delivery, no additional license grant or third-party assets implied. Actual installed Pocket, Office, browser/mobile and live site not verified. Normal integration review only, no automatic registry activation.
