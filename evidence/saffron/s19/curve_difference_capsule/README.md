# Saffron Exact Abstract Curve Difference Toolkit

Compare two supplied piecewise-linear abstract curves with exact fractions, calculate signed and absolute common-domain area including crossings, and explicitly separate known supported segments from missing or unsupported intervals. No extrapolation or interpretation as time, physical quantities, forecasts, finance or consequential decisions.

## Run offline
Python 3.12 standard library; Node 24 only for independent numerical reference. No installs or network calls. Extract into one ordinary local folder outside cloud-sync storage if desired. From that folder:
- `python3 -B curve_difference.py < curve-example.json`
- `python3 -B difference_display.py < display-example.json`
- `python3 -B sparse_difference.py < example.json`
- `python3 -B difference_csv.py < example.json > comparison.csv`
- `python3 -B difference_xlsx.py < example.json > workbook.zip`
- `python3 -B difference_report.py < example.json > report.html`
- `python3 -B difference_svg.py < example.json > support.svg`
- `python3 -B -m unittest -v`
- `python3 -B oracle.py`, `python3 -B grid.py`, `python3 -B contrast.py`, `python3 -B node_compare.py`.

Open the passive HTML/SVG examples; workbook ZIP contains literal text cells, not formulas. Exact JSON fractions are authoritative. CSV contains canonical JSON cells, not plain numbers; no formula evaluation. Up to 32 knots per side, rational-string bound, explicit input and output limits; full area is unavailable when any positive-length common interval is unsupported. The SVG rows are categorical, not scaled distances. No native Pocket integration, Office invocation, browser measurements, assistive technology or installed/deployed behavior verified. Original Saffron source from exact reviewed PR pins in SOURCE_MANIFEST.json. No independent license grant inferred from repository publication; integration lead reviews rights before redistribution.
