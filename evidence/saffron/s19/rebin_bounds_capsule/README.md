# Saffron Exact Abstract Histogram Rebin Bounds Toolkit
This source-only companion calculates attainable marginal target-bin mass bounds given nonnegative mass in source bins and no within-bin distribution assumption. Partitions share a half-open abstract domain. Individual extrema need not coexist; unknown input is never imputed. Unbounded upper stays explicit, not a finite placeholder. No physical, time, financial, predictive or safety-critical interpretation.

Python 3 standard library, Node only for independent oracle. Use a local non-synced folder. All original synthetic source/evidence pinned in SOURCE_MANIFEST.json; no broader redistribution rights inferred. No external services or credentials.

Fixed offline commands:
```
python3 -B rebin_bounds.py < rebin-example.json
python3 -B rebin_display.py < display-example.json
python3 -B sparse_rebin.py < example.json
python3 -B rebin_csv.py < example.json > output.csv
python3 -B rebin_xlsx.py < example.json > output-workbook.zip
python3 -B rebin_report.py < example.json > output.html
python3 -B rebin_svg.py < example.json > output.svg
python3 -B -m unittest -v
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B node_compare.py
```
Sample sparse source includes observed 1 and zero, absent/null/blank/invalid. Full mass unknown, two target upper bounds unbounded, one exact zero. The workbook is literal text; static report and SVG are passive. No installed Pocket, Office, real browser, clean-machine or deployment verification.

Private capsule SHA-256 3098c258cded08f272b418c20a881d0f46494cda2ce040c34cd9ae917be58ff2, 43794 bytes; 41 files. No private archive published.
