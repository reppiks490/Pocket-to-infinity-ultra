# Canonical category pair evidence CSV
16 columns, 36–163 data rows. Each cell is canonical JSON text; raw literal input, absent/null/blank/invalid, true zero, observed-only proportions and full availability retain their meaning. Aggregate full and observed results stay separate. Category contribution fields refer to the observed subset; full values coincide only when complete. Do not evaluate cells as formulas.
```
python3 -B -m unittest -v
python3 -B pairs_csv.py < example.json > output.csv
```
Abstract synthetic counts only; no population inference.
