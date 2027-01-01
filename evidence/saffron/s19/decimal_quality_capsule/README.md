# Exact decimal representation and display quality toolkit
Original Saffron standard-library components for ordinary supplied abstract rational values. Determine whether a finite decimal exists, minimal exact decimal places, declared place fit, and actual fixed-place display error using half-even or half-up. Sparse rows preserve missing observations and true zero; no inferred measurement precision, imputation, physical or financial interpretation.

From the extracted folder (Python 3.12, optional Node independent oracle):
- python3 -B decimal_representation.py <core-example.json
- python3 -B decimal_display.py <display-example.json
- python3 -B sparse_decimal.py <example.json
- python3 -B decimal_csv.py <example.json >output.csv
- python3 -B decimal_xlsx.py <example.json >output.zip (literal cells only)
- python3 -B decimal_report.py <example.json >output.html
- python3 -B decimal_svg.py <example.json >output.svg
- python3 -B -m unittest -v
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py; python3 -B node_compare.py

Source pins and Git blob hashes in SOURCE_MANIFEST.json; reuse subject to repository's actual rights. Clean extracted cloud scratch proof only; not clean-machine, Office/browser/mobile, installed Pocket or deployment.
