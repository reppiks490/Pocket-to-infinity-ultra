# Exact polynomial node toolkit

Exact bounded Newton interpolation through 2–12 distinct rational nodes, up to 64 requested in-range queries. Exact degree, coefficients and node residual, signed decimal display residual against the exact polynomial, missing-node coverage. A known-subset polynomial is not the full polynomial and cannot reconstruct missing nodes. Outside queries remain null. Literal CSV and workbook archive, passive HTML ordinal query status tiles with complete ledger. No extrapolation, prediction, causal or physical-model claim. Existing Python 3 standard library only.

Open example.html or complete.html offline; example.csv and example-workbooks.zip contain literal data. With Python installed:
- python3 -B -m unittest -v
- python3 -B poly_interp.py < poly-example.json
- python3 -B poly_round.py < round-example.json
- python3 -B poly_coverage.py < example.json
- python3 -B poly_csv.py < example.json > report.csv
- python3 -B poly_xlsx.py < example.json > workbooks.zip
- python3 -B poly_report.py < complete.json > report.html
- python3 -B oracle.py; python3 -B grid.py; python3 -B geometry_check.py; python3 -B layout_check.py

SOURCE_PINS.json identifies exact reviewed original Saffron source and SHA256SUMS detects altered files. No third-party dependencies or formula execution. Clean scratch replay only; installed Pocket, actual browser, Office, accessibility and mobile behavior not verified.
