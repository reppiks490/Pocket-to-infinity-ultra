# Exact rectangle coverage toolkit

For 1–32 abstract positive half-open axis-aligned rectangles, use rational coordinate strings. Calculates union, overlap covered at least twice, sum area, bounding box, uncovered box and multiplicity histogram. Sparse inputs distinguish incomplete or invalid extent and keep known-subset bounds separate. Percentages conserve 100 with exact areas retained. Preview is equal aspect quantized only after exact normalization; omitted tiny rectangles disclosed. No physical dimensions, geographic mapping, prediction or safety-critical use.

Open example.html offline; example.csv and example-workbooks.zip contain literal rows. With Python 3 standard library:
- python3 -B -m unittest -v
- python3 -B rectangle_coverage.py < union-example.json
- python3 -B rect_round.py < round-example.json
- python3 -B rect_sparse.py < example.json
- python3 -B rect_csv.py < example.json > report.csv
- python3 -B rect_xlsx.py < example.json > workbooks.zip
- python3 -B rect_report.py < example.json > report.html
- python3 -B oracle.py; python3 -B grid.py; python3 -B geometry.py; python3 -B contrast.py

Exact source provenance is SOURCE_PINS.json; SHA256SUMS detects changed files. Original standalone Saffron code with reviewed pinned workbook producer. Clean scratch replay only, installed Pocket/browser/Office/mobile/assistive technology unverified.
