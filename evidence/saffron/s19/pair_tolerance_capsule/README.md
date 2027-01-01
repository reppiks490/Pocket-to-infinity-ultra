# Exact reference-pair tolerance and display quality toolkit
Original Saffron standard-library components for supplied ordinary abstract numerical pairs. Inclusive exact comparison against max(declared absolute, declared relative × |reference|). Exact result is authoritative; counterfactual comparison of rounded displays identifies apparent false passes/fails but does not change the decision. Sparse observations distinguish separate reference/candidate states and observed-only denominator, no imputation. No inferred tolerance, safety-critical, physical or financial interpretation.

From the extracted folder (Python 3.12, optional Node independent oracle):
- python3 -B pair_tolerance.py <core-example.json
- python3 -B tolerance_display.py <display-example.json
- python3 -B sparse_tolerance.py <example.json
- python3 -B tolerance_csv.py <example.json >output.csv
- python3 -B tolerance_xlsx.py <example.json >output.zip (literal only)
- python3 -B tolerance_report.py <example.json >output.html
- python3 -B tolerance_svg.py <example.json >output.svg
- python3 -B -m unittest -v
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py; python3 -B node_compare.py

Source pins and Git blob hashes in SOURCE_MANIFEST.json; reuse subject to repository's actual rights. Clean extracted cloud scratch proof only; not clean-machine, Office/browser/mobile, installed Pocket or deployment.
