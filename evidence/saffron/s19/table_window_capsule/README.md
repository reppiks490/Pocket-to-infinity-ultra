# Saffron Exact Abstract Table Window Toolkit
Compute exact totals and arithmetic means for bounded rectangular selections of supplied abstract numeric tables. Missing cells retain absent/null/blank/invalid/observed states. Each independent window reports an observed-only denominator and exact coverage; full totals require complete coverage. No observation is unavailable, not zero. Signed display discrepancy stays visible. Overlapping windows are not a partition. No physical, spatial, temporal, financial, predictive or safety-critical interpretation.

Python 3 standard library, Node only for independent oracle. Original synthetic source and pinned evidence in SOURCE_MANIFEST.json; no broader redistribution rights inferred. Use a local nonsynced folder.

```
python3 -B table_window.py < window-example.json
python3 -B table_window_display.py < display-example.json
python3 -B sparse_table_window.py < example.json
python3 -B table_window_csv.py < example.json > output.csv
python3 -B table_window_xlsx.py < example.json > output-workbook.zip
python3 -B table_window_report.py < example.json > output.html
python3 -B table_window_svg.py < example.json > output.svg
python3 -B -m unittest -v
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B node_compare.py
```
Sample includes 6 declared cells, 2 observed (0 and 2), exact observed total 2 and observed mean 1, coverage 1/3; full total unavailable. Another window has no observations, another exact observed zero. No actual Office, browser, installed Pocket, clean-machine or deployment proof.

Private capsule SHA-256 0b8223029676c1de3a31122a146873068632f1900f7da41844f99a51268db089, 43845 bytes, 41 files. No private archive published.
