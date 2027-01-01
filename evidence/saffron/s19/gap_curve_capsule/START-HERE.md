# Gap-aware curve toolkit

Original synthetic ordinary coordinate analysis. Exact piecewise linear interpolation, signed trapezoid area, floating collapse diagnostics, conserved display rounding, no interpolation across missing endpoints. The example HTML includes a corrected dashed gap outline and exact values. Start with example.html, example.csv, example-workbooks.zip. Files base-example.json, round-example.json and example.json are editable synthetic samples. No extrapolation, prediction, real measurement or actual Office/browser/installed host claim.

Run from the extracted directory with already installed Python:
- python3 -B -m unittest -v
- python3 -B curve.py < base-example.json
- python3 -B curve_round.py < round-example.json
- python3 -B curve_gap.py < example.json
- python3 -B curve_csv.py < example.json > report.csv
- python3 -B curve_xlsx.py < example.json > workbooks.zip
- python3 -B curve_report.py < example.json > report.html
- python3 -B verify_curve.py; python3 -B verify_grid.py; python3 -B verify_geometry.py; python3 -B inspect_layout.py

Curve coordinate strings are bounded decimal values; physical dimensions are not inferred. Display quantization can make tiny gaps coincide; exact text authoritative. Workbook is bounded and literal; no formula execution. SOURCE_PINS.json identifies exact reviewed original files; SHA256SUMS detects changed members. No private archive or third-party dependency packaged.
