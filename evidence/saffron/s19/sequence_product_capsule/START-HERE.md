# Exact abstract coefficient product toolkit

For two finite abstract sequences of 1–32 rational strings, calculates up to 63 exact product-sum coefficients. Includes exact cancellation diagnostics and explicit naive floating sum error; signed conserved display with half-even/half-away total. Sparse positions preserve typed absence, null, blank, invalid and observed zero; known partial coefficient sums separate from full values. Unknown pairs are not silently imputed. Literal CSV, XLSX and passive signed ordinal report with explicit partial/unknown/tiny markers. No signal, time, physical, trading or predictive interpretation.

Open example.html offline; example.csv and example-workbooks.zip contain literal rows. With Python 3 standard library:
- python3 -B -m unittest -v
- python3 -B sequence_product.py < product-example.json
- python3 -B sequence_round.py < round-example.json
- python3 -B sequence_sparse.py < example.json
- python3 -B sequence_csv.py < example.json > report.csv
- python3 -B sequence_xlsx.py < example.json > workbooks.zip
- python3 -B sequence_report.py < example.json > report.html
- python3 -B oracle.py; python3 -B grid.py; python3 -B geometry.py; python3 -B contrast.py

SOURCE_PINS.json contains exact original source hashes and SHA256SUMS detects altered members. Reviewed original standalone source and pinned literal workbook producer. Clean scratch replay only, installed Pocket/browser/Office/mobile/assistive technology unverified.
