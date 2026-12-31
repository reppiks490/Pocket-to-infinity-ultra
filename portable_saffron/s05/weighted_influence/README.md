# Saffron S05 — exact descriptive weighted influence

Investigate how an ordinary weighted mean changes if each observation is removed. Exact rational weighted mean, weight shares, concentration sum of squared normalized weights, effective sample size (inverse concentration), leave-one-out means/deltas and tied most influential **positive-weight** row IDs. This is a descriptive diagnostic, not a confidence interval, inferential sample size, outlier decision, causal effect or prediction. Zero-weight rows have no influence; removing the only positive-weight row leaves no mean. Ties retain input order, no silent missingness/imputation.

```sh
python3 influence.py < example.json
python3 -m unittest -v test_influence.py
```

Example weights 1 and 3 on values 10 and 20: weighted mean 35/2, effective sample size 8/5, removal changes +5/2 and -15/2, respectively. Selection labels are descriptive. Inputs: 1–64 unique observations, signed decimal strings of up to 18 whole and 12 fractional digits, nonnegative weights with positive total, max 65,536 bytes. No exponent notation, invalid types refused; exit 2 on invalid input; exact fractions are strings. No network, dependencies, or native Pocket invocation.

Python 3.12.16: eight actual CLI subprocess tests passed after red missing script, including normal, zero weight, tied influence, common weight scaling, exact rationals, invalid negative/all-zero weights, duplicate IDs, malformed values and row limit. This is not full project test evidence.
