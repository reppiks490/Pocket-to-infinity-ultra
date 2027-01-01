# Exact table window totals
Compute exact sum and arithmetic mean for up to 32 half-open rectangular selections in a supplied rectangular numeric table (1–16 rows and columns). Rows and columns are abstract table indices, never physical location or time. Rational strings, exact signed cancellation, explicit malformed/empty/out-of-bounds refusal; bounded exact intermediate sums. Overlapping queries are independent and must not be summed as a partition.
```
python3 -B table_window.py < example.json
python3 -B -m unittest -v test_table_window
```
No prediction, physical, geographic, financial or safety-critical use.
