# Exact abstract equality-set toolkit

Find exact equality points and closed plateaus of a supplied abstract piecewise linear function at a specified target. Up to 64 strictly increasing rational coordinates; observed edges only when data is incomplete. No bridging missing vertices, extrapolation, or inferred complete equality set. Separate rounded display from exact endpoints. Independent display rounding audit, typed CSV, literal workbook and static HTML/SVG. No financial, physical, navigation, real-population or predictive inference.

Offline Python 3 standard library:
- python3 -B -m unittest -v
- python3 -B level_set.py < level-set-example.json
- python3 -B level_display.py < display-example.json
- python3 -B sparse_level.py < example.json
- python3 -B level_csv.py < example.json > report.csv
- python3 -B level_xlsx.py < example.json > workbooks.zip
- python3 -B level_report.py < example.json > report.html
- python3 -B level_svg.py < example.json > report.svg
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py example.html example.svg
- Optional Node 24.24.0: python3 -B node_compare.py (independent integer subset)

SOURCE_PINS.json and SHA256SUMS preserve exact reviewed source and original synthetic examples; no new license grant. Clean scratch proof only, not installed Pocket, Office, browser/mobile/accessibility or deployment.
