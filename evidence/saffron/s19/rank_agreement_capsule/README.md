# Saffron Exact Descriptive Paired Midrank Agreement Toolkit
Compute descriptive rank agreement on supplied matched abstract rational pairs, using averaged tie ranks. Signed exact coefficient represented by sign and exact squared magnitude; outward and nearest decimal display using integer square-root comparisons. Sparse pairs are explicitly excluded before re-ranking, not imputed; subset is not an estimate of full data. Constant and insufficient pairs unavailable. No inference, p-values, forecasting, trading, physical/time or financial interpretation.

Python 3 standard library, Node only for independent oracle. Original synthetic sources and exact pins in SOURCE_MANIFEST.json; no broader redistribution rights inferred. Use a local nonsynced folder.

```
python3 -B rank_agreement.py < rank-example.json
python3 -B rank_agreement_display.py < display-example.json
python3 -B sparse_rank_agreement.py < example.json
python3 -B rank_agreement_csv.py < example.json > output.csv
python3 -B rank_agreement_xlsx.py < example.json > output-workbook.zip
python3 -B rank_agreement_report.py < example.json > output.html
python3 -B rank_agreement_svg.py < example.json > output.svg
python3 -B -m unittest -v
python3 -B oracle.py
python3 -B grid.py
python3 -B contrast.py
python3 -B node_compare.py
```
Sample 3 of 6 declared pairs complete: positive sign, squared magnitude 3/4, nearest .866 with outward .866–.867. Full coefficient unavailable. No actual Office, browser, installed Pocket, clean machine or deployment proof.

Private capsule SHA-256 4df2f405dc5d963c144e119b696cefa34fca59f0ad98b216335544dce4cddd91, 42776 bytes, 41 files. No private archive published.
