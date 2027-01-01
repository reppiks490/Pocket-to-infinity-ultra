# Certified interval display rounding

`python3 -B -m unittest -v` and `python3 -B interval_round.py < example.json`. Supply bounded integer or rational string endpoints, digits 0–18, half_even/half_up. Outward floor/ceiling always encloses interval; nearest value certified only when both endpoints round identically. Ambiguous intervals explicitly null. Negative and midpoint controls. Example consumes #751 path-length interval. Five methods after red 1 failure/4 errors, five refusals. No physical measurement authority.
