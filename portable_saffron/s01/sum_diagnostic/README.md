# Saffron S01 — exact decimal summation diagnostic

Compare the same decimal measurements summed by a naive left fold and Python math.fsum. Exact rational sums of original decimals and their actual binary float representations distinguish input conversion loss from arithmetic cancellation. Errors and tolerance use exact fraction strings; the returned float values are informational. Choose a nonnegative absolute tolerance; no arbitrary execution, network, or packages.

```sh
python3 sum_diagnostic.py < example.json
python3 -m unittest -v test_sum.py
```

The example sums 10,000,000,000,000,000 + 1 - 10,000,000,000,000,000. Exact sum 1, naive 0, fsum 1; the exact tolerance 0 distinguishes them. For 10000000000000001 and -10000000000000000, even fsum cannot recover information lost when converting the first input to float. 1–64 signed decimal strings, up to 18 whole and 12 fractional digits, no exponent notation, 65536 byte input limit. Exit 2 is refusal; exit 0 is a report even if a tolerance fails. Does not prove any arbitrary numerical technique, actual native Pocket host, or real-world measurement precision.

Python 3.12.16: eight actual CLI subprocess cases passed after red (missing script), including cancellation reversal, exact controls, representation loss, decimal precision, invalid value/bounds and negative tolerance. No full project tests or native host invocation.
