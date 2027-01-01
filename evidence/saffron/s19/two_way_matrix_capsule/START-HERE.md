# Exact two-way table rounding toolkit

Ordinary abstract 1–8 by 1–8 nonnegative rational tables. Independent nearest-cell half-even/up rounding diagnostics show margin errors. Two-way rounding takes explicit integer row/column targets, each floor or ceil of original exact margin and common grand total. Returns a deterministic feasible floor/ceil matrix preserving every target or explicit infeasible, not an optimum. Sparse coverage keeps absent/null/blank/invalid/observed zero distinct and will not round partial tables. Literal CSV, workbook archive, passive visual report with ordinal cell status. Not a real-world allocation, financial or decision authority. Existing Python 3 standard library only.

Open example.html or complete.html offline; example.csv and example-workbooks.zip contain literal data. With Python installed:
- python3 -B -m unittest -v
- python3 -B matrix_diagnostic.py < diagnostic-example.json
- python3 -B matrix_round.py < round-example.json
- python3 -B matrix_coverage.py < example.json
- python3 -B matrix_csv.py < example.json > report.csv
- python3 -B matrix_xlsx.py < example.json > workbooks.zip
- python3 -B matrix_report.py < complete.json > report.html
- python3 -B oracle.py; python3 -B grid.py; python3 -B geometry_check.py; python3 -B layout_check.py

SOURCE_PINS.json identifies exact reviewed original Saffron source and SHA256SUMS detects altered files. No dependencies or formula execution. Clean scratch replay only; installed Pocket, actual browser, Office, accessibility and mobile behavior not verified.
