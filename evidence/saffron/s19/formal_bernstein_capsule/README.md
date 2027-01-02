# Saffron formal Bernstein enclosure toolkit
Exact bounded rational coefficients on the abstract unit interval; convex hull enclosures, not certified exact extrema. Midpoint subdivision only. Missing supplied coefficients are not imputed. Decimal bounds round outward; at t=0 an observed constant can remain known despite missing higher powers.
No extrapolation, physical geometry, targeting, prediction, financial interpretation, external providers, installation, or live host claims.

Requires Python 3.12+ standard library; Node 24 was tested for the independent cross-runtime oracle. From this directory:
```
python3 -B -m unittest -v
python3 -B bernstein.py < core-example.json
python3 -B bernstein_display.py < display-example.json
python3 -B sparse_bernstein.py < example.json
python3 -B bernstein_csv.py < example.json > output.csv
python3 -B bernstein_xlsx.py < example.json > workbook.zip
python3 -B bernstein_report.py < example.json > report.html
python3 -B bernstein_svg.py < example.json > report.svg
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B compare.py
```
Compare to the corresponding supplied expected and result files. The workbook archive includes a manifest and literal text/typed sheets, not live formulas. Actual Office, browser rendering, mobile and installed Pocket NOT_RUN. Source origin is the reviewed repository branches in SOURCE_MANIFEST.json. Only original Saffron source and synthetic examples; no claim of a separately granted third-party license. No private records included.
