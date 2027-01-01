# Exact aligned category count comparison toolkit

Ordinary abstract 1–128 explicit category IDs with nonnegative integer strings. Distinguish raw overlap, union mass and Jaccard from normalized share differences, total variation and overlap. Balanced comparative decimal percent displays conserve 100% per side and difference zero; exact shares retained. Sparse coverage separates missing/null/blank/invalid/observed zero and compares paired-known categories only when both selected totals positive; subset renormalization is not the full comparison. Literal CSV, workbook and passive ordinal direction report. No inference, personal classification or prediction. Existing Python 3 standard library only.

Open example.html or complete.html offline; example.csv and example-workbooks.zip contain literal data. With Python installed:
- python3 -B -m unittest -v
- python3 -B histogram_compare.py < compare-example.json
- python3 -B histogram_round.py < round-example.json
- python3 -B histogram_coverage.py < example.json
- python3 -B histogram_csv.py < example.json > report.csv
- python3 -B histogram_xlsx.py < example.json > workbooks.zip
- python3 -B histogram_report.py < complete.json > report.html
- python3 -B oracle.py; python3 -B grid.py; python3 -B geometry_check.py; python3 -B layout_check.py

SOURCE_PINS.json lists exact original source and SHA256SUMS detects altered members. No third-party dependency or formula execution. Clean scratch replay only, installed Pocket/browser/Office/mobile/assistive technology unverified.
