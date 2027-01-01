# Saffron Exact Formal Polynomial Product Toolkit
Original standalone educational algebra tools: two supplied 1–32 finite ascending-degree rational coefficient arrays, exact full formal product with trailing zeros preserved. Independent decimal displays, exact residuals, sparse required/observed/missing product-term coverage and literal export. No imputation. No physical signal, filtering, control, forecast, finance, or other consequential interpretation.

Open example.html or example.svg locally to inspect passive output. The sample workbook ZIP includes literal CSV, JSON, workbook, and manifest. Edit copies of the sample inputs. Python 3.12+ and standard library; Node 24 for the independent BigInt check.
- `python3 -B polynomial_product.py < product-example.json`
- `python3 -B product_display.py < display-example.json`
- `python3 -B sparse_product.py < example.json`
- `python3 -B product_csv.py < example.json > report.csv`
- `python3 -B product_xlsx.py < example.json > report.zip`
- `python3 -B product_report.py < example.json > report.html`
- `python3 -B product_svg.py < example.json > report.svg`
- `python3 -B -m unittest -v`
- `python3 -B oracle.py`, `python3 -B grid.py`, `python3 -B contrast.py example.html example.svg`, `python3 -B node_compare.py`

Source manifest pins exact Git objects in David's project. Original Saffron review candidates; private delivery, no additional license grant or third-party assets implied. Actual installed Pocket, Office, browser/mobile and live-site acceptance not established. Use normal integration review, no automatic registry activation.
