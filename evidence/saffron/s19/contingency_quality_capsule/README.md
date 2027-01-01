# Exact descriptive count-table reference toolkit
Original Saffron standard-library components for supplied abstract integer count tables. Exact product-of-margins reference, residual and positive-expected contributions; independently rounded displays can drift from row/column/grand margins. Sparse cell states and complete-only overall reference. No imputation, statistical significance/p-values, population inference, personal ranking, physical or financial interpretation.

From the extracted folder (Python 3.12, optional Node independent oracle):
- python3 -B contingency.py <core-example.json
- python3 -B contingency_display.py <display-example.json
- python3 -B sparse_contingency.py <example.json
- python3 -B contingency_csv.py <example.json >output.csv
- python3 -B contingency_xlsx.py <example.json >output.zip (literal only)
- python3 -B contingency_report.py <example.json >output.html
- python3 -B contingency_svg.py <example.json >output.svg
- python3 -B -m unittest -v
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py; python3 -B node_compare.py

Source pins and Git blob hashes in SOURCE_MANIFEST.json; reuse subject to repository's actual rights. Clean extracted cloud scratch proof only; not clean-machine, Office/browser/mobile, installed Pocket or deployment.
