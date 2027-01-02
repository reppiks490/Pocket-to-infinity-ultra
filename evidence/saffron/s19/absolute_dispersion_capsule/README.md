# Saffron exact absolute dispersion toolkit
Exact rational mean, midpoint median, unscaled median absolute deviation and mean absolute deviations about mean/median. Independent rounded display, explicit round-first counterfactual, conditional observed subset and full availability, canonical CSV, literal workbook, passive HTML and SVG. No anomaly classifier, personal scoring, physical/financial inference.
Python 3.12+ standard library; Node 24 tested for fixed oracle. Mixed-denominator cross-runtime vectors are limited to 16 values; selected common-denominator high-offset vectors reach 128. The initial broader mixed-denominator run was interrupted, not a passing test or benchmark. Actual Office/browser/mobile/installed/deployed NOT_RUN.
```
python3 -B -m unittest -v
python3 -B dispersion.py < core-example.json
python3 -B dispersion_display.py < display-example.json
python3 -B sparse_dispersion.py < example.json
python3 -B dispersion_csv.py < example.json > output.csv
python3 -B dispersion_xlsx.py < example.json > workbook.zip
python3 -B dispersion_report.py < example.json > report.html
python3 -B dispersion_svg.py < example.json > report.svg
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B compare.py
```
Compare to pinned expected files. Source manifest lists exact original Saffron repository source and synthetic examples; no separate third-party license claim. Clean scratch extraction, not clean-machine install verification.
