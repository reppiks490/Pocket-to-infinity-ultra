# Saffron Exact Abstract Category Partition Toolkit

Compare two supplied disjoint labeled interval lists on an explicit rational domain. Distinguish matching, different, left-only, right-only and neither-covered exact lengths. Unknown labels never imply equality; separate absent/null/blank/invalid/uncovered states. Conserved display rounds only for presentation and explicitly refuses exact lengths beyond the display input bound.

## Run offline
Python 3.12 standard library; Node 24 only for independent reference. Extract into a local folder. No installs or network:
- `python3 -B category_partition.py < category-example.json`
- `python3 -B category_length_display.py < display-example.json`
- `python3 -B sparse_category_partition.py < example.json`
- `python3 -B category_csv.py < example.json > coverage.csv`
- `python3 -B category_xlsx.py < example.json > workbook.zip`
- `python3 -B category_report.py < example.json > report.html`
- `python3 -B category_svg.py < example.json > category.svg`
- `python3 -B -m unittest -v`
- `python3 -B oracle.py`, `python3 -B grid.py`, `python3 -B contrast.py`, `python3 -B node_compare.py`.

Up to32 supplied intervals per side, 129 atoms, explicit bounded rational and label schema. Half-open abstract domain, not physical or elapsed time, no consequential interpretation. Exact JSON is authoritative, CSV uses canonical typed JSON cells, XLSX literal text, no formulas. Tiny positive SVG width is explicitly indicated; long exact labels in JSON. No Office/browser/installed native Pocket or deployed proof. Original Saffron source exact pins in SOURCE_MANIFEST.json; no independent license grant inferred from publication, integration lead reviews rights.
