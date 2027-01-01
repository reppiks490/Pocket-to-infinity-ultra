# Exact rational radix representation toolkit

Ordinary signed rational number formatting, bases 2–36, exact terminating/repeating/truncated expansion up to 128 digits, fixed-place rounding 0–32 places with exact half-even/half-away and residual. Strict reversible literal finite/repeating parser, truncated suffix refused. Sparse 64-item batch preserves absent/null/blank/invalid/zero, observed truncated distinct. Literal CSV/XLSX and static HTML/SVG. Prefix error = original minus finite prefix; rounding error = rounded minus original. No hardware, cryptography, or application-specific inference.

Open example.html or example.svg offline; example.csv and example-workbooks.zip contain literal rows. Python 3 standard library:
- python3 -B -m unittest -v
- python3 -B radix_expand.py < expand-example.json
- python3 -B radix_round.py < round-example.json
- python3 -B radix_parse.py < parse-example.json
- python3 -B radix_sparse.py < example.json
- python3 -B radix_csv.py < example.json > report.csv
- python3 -B radix_xlsx.py < example.json > workbooks.zip
- python3 -B radix_report.py < example.json > report.html
- python3 -B geometry.py < example.json > report.svg
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py

SOURCE_PINS.json exact source and SHA256SUMS detect altered members. Original reviewed standalone source and pinned literal writer. Clean scratch replay only; installed Pocket/browser/Office/mobile/assistive technology unverified.
