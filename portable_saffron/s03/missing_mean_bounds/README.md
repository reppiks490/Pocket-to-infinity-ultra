# Saffron S03 — missing-observation mean bounds

Get an observed-only mean and a conditional lower/upper bound on the mean of **all rows**, without filling a missing value or pretending the observed mean is population-wide. Caller supplies an explicit plausible numeric range per column. For n rows, observed sum S and m missing values, exact endpoints are (S+m*lower)/n and (S+m*upper)/n. This is a deterministic sensitivity interval under stated assumptions, not a statistical confidence interval, prediction or imputation. Counts distinguish absent keys, null, blank text, true zero, nonzero numeric, booleans, other text and other values. If any nonmissing cell has an invalid type or observed number contradicts the specified range, no full-population bounds are given, and the reason is explicit.

```sh
python3 mean_bounds.py < example.json
python3 -m unittest -v test_bounds.py
```

Example: five rows, observed 0 and 8, three absent/null/blank. Observed mean 4; if missing values truly range 0–10, full mean ranges 8/5 to 38/5. All missing has no observed mean; no missing yields equal endpoints. Fractions are exact strings. Input cap: 65,536 bytes, 1–64 rows, 1–16 uniquely named columns, each numeric has up to 18 whole and 12 fractional digits, no exponent notation, NaN or infinity. Exit 0 means a report, even if bounds unavailable; exit 2 refuses malformed envelope or assumptions. No external sources or network.

Python 3.12.16: nine subprocess CLI cases passed after initial missing-script red, including mixed values, no observations, complete data, invalid types, range contradiction, multicolumn, exact decimal fractions and input bounds. Not a native Pocket invocation, CSV parser, missingness mechanism estimator, inference about real population or full project test.
