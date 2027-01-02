# Exact sparse dispersion CSV
22 columns 19–146 rows; canonical JSON cells, observed subset vs full, exact/decimal/round-first counterfactual and delta, original/observed indices. Two maximum CSV outputs match independent S09 reference bytes. No formulas, no imputation or classification.
```
python3 -B -m unittest -v
python3 -B dispersion_csv.py < example.json > output.csv
```
