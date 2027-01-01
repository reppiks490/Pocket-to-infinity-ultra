# Saffron Exact Formal Polynomial Calculus Toolkit

Compute exact rational derivative coefficients, zero-constant primitive, endpoint values and oriented signed integral for supplied formal polynomials. Sparse coefficients stay unknown except when their exact functional influence is zero. Known subtotals and full results are distinct; no imputation. Independent signed rounding and residuals preserve exact quantities.

## Offline use
Python 3.12 standard library; Node 24 only for independent reference. Extract into one local folder. No network or installs.
- `python3 -B polynomial_calculus.py < calculus-example.json`
- `python3 -B calculus_display.py < display-example.json`
- `python3 -B sparse_calculus.py < example.json`
- `python3 -B calculus_csv.py < example.json > calculus.csv`
- `python3 -B calculus_xlsx.py < example.json > workbook.zip`
- `python3 -B calculus_report.py < example.json > report.html`
- `python3 -B calculus_svg.py < example.json > matrix.svg`
- `python3 -B -m unittest -v`
- `python3 -B oracle.py`, `python3 -B grid.py`, `python3 -B contrast.py`, `python3 -B node_compare.py`.

1–32 coefficients in ascending power order, explicit rational bounds in original orientation. Formal abstract math only; no physical/time/financial or consequential analysis. Exact JSON is authoritative, canonical CSV uses typed JSON cells; XLSX stores literal text, no formula execution. Static dependency matrix is categorical, not inferred curve. Browser, Office, assistive tech, installed Pocket and deployment unverified. Original Saffron source exact Git pins in SOURCE_MANIFEST.json; integration lead reviews redistribution rights.
