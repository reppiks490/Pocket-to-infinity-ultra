# Saffron exact category pair evidence toolkit
Compare same/different-category two-draw proportions with and without replacement for supplied abstract counts. Independently rounded percentages expose drift, missing counts stay missing, and the observed subset is explicitly conditional rather than a full population estimate. Exact ratio text, inert typed CSV, literal workbook, passive HTML and SVG. No personal grouping, inference, financial/physical interpretation or external providers.
Python 3.12+ standard library; Node 24 tested for the fixed independent oracle. From this directory:
```
python3 -B -m unittest -v
python3 -B category_pairs.py < core-example.json
python3 -B pair_display.py < display-example.json
python3 -B sparse_pairs.py < example.json
python3 -B pairs_csv.py < example.json > output.csv
python3 -B pairs_xlsx.py < example.json > workbook.zip
python3 -B pairs_report.py < example.json > report.html
python3 -B pairs_svg.py < example.json > report.svg
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B compare.py
```
Compare to corresponding pinned expected and result files. No actual Office, browser, mobile, installed Pocket or deployed verification; only clean scratch extraction/replay. Original Saffron source and synthetic examples, provenance in SOURCE_MANIFEST.json; no separate third-party license claimed.
