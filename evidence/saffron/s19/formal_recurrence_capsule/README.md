# Saffron Exact Finite Formal Recurrence Toolkit
Calculate a bounded finite formal sequence from supplied rational coefficients, initial seeds and bias. Show exact lag contributions, signed rounding and reconciliation. Sparse input keeps unknown seed symbols independent, allowing exact terms only when every unknown weight cancels; constant projection is not imputation. No fitting, prediction, physical/time/financial or safety-critical interpretation.

Python 3 standard library; Node only for independent oracle. Original synthetic reviewed source/evidence, exact pins in SOURCE_MANIFEST.json. No broader redistribution rights inferred. Use a local nonsynced folder. No external services.

```
python3 -B recurrence.py < recurrence-example.json
python3 -B recurrence_display.py < display-example.json
python3 -B sparse_recurrence.py < example.json
python3 -B recurrence_csv.py < example.json > output.csv
python3 -B recurrence_xlsx.py < example.json > output-workbook.zip
python3 -B recurrence_report.py < example.json > output.html
python3 -B recurrence_svg.py < example.json > output.svg
python3 -B -m unittest -v
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B node_compare.py
```
Sample sparse seeds unknown and zero under coefficients 1,-1 produce exact zero at index 4 even though each contribution is unknown; contribution reconciliation remains unavailable. Office, browser, installed Pocket, clean-machine and deployment not verified.

Private capsule SHA-256 38c723ec91ac2fda3bf18d1f12e09362abd47f3899bd3ff6bb9106820cdbe410, 44170 bytes; 41 files. No private archive published.
