# Exact finite formal recurrence
For supplied rational coefficients, seed terms and affine bias, compute a bounded, finite formal sequence and show exact per-term contributions in decreasing lag order. No fitting, prediction, actual time series, physical model, trading, external inputs, or inferred recurrence. Coefficients/seeds/bias accept signed bounded rational strings; order 1–8, 1–32 terms (at least order), exact aggregate size capped, unsupported values refused.
```
python3 -B recurrence.py < example.json > output.json
python3 -B -m unittest -v test_recurrence
```
Exact rational strings are authoritative, no floating rounding.
