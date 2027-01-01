# Saffron Exact Abstract Interval-Rank Toolkit
Original standalone educational numerical utilities for independent closed rational intervals with unique abstract labels. Compute exact marginal ascending competition-rank bounds (1 plus strictly lower count), possible/certain ties, fraction strictly lower among other observed items, directed display and certified nearest labels. This does not determine actual or joint ordering, probability or a population percentile. Missing input remains unavailable, not imputed. Not for people, consequential decisions, finance, physical or safety-critical applications.

Open example.html or example.svg locally to inspect the passive sample. The sample workbook ZIP contains literal JSON-cell CSV and workbook plus manifest. To use with your own synthetic data, edit a copy of example.json. In a terminal in the extracted folder (Python 3.12+, standard library; Node 24 for the independent cross-runtime check):
- `python3 -B rank_bounds.py < rank-example.json`
- `python3 -B rank_display.py < display-example.json`
- `python3 -B sparse_rank.py < example.json`
- `python3 -B rank_csv.py < example.json > report.csv`
- `python3 -B rank_xlsx.py < example.json > report.zip`
- `python3 -B rank_report.py < example.json > report.html`
- `python3 -B rank_svg.py < example.json > report.svg`
- `python3 -B -m unittest -v`
- `python3 -B oracle.py`, `python3 -B grid.py`, `python3 -B contrast.py example.html example.svg`, `python3 -B node_compare.py`

Source manifest pins exact Git objects in David's project. Original Saffron review candidates, private delivery; no additional license grant or third-party assets implied. No native installed Pocket, actual Office, mobile viewport, screen-reader, or live-site acceptance established. Chromium executable missing in the available environment. Use ordinary review/PR integration, not automatic registry activation.
