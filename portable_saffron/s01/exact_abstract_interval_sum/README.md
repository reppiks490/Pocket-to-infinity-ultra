# Exact abstract interval totals
Given independent scalar intervals with explicit open/closed endpoints, compute the exact attainable sum interval and whether a specified rational total is possible. This does not recover any actual source value, assume a probability distribution, or apply to linked constraints, physical control, financial or predictive systems.
Run with Python 3 standard library: `python3 -B interval_sum.py < example.json`. Test: `python3 -B -m unittest -v`.
1–64 intervals, signed rational/decimal literals up to 64 characters, 64KiB CLI bound. Empty intervals and reversed bounds refused. Exact point intervals require both ends closed.
