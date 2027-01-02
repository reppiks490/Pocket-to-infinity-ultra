# Exact category pair proportions
For supplied abstract counts, compare same/different category paired observations with and without replacement, and effective category count (inverse concentration). Undefined denominators return null; true zero remains zero. Counts do not represent people, trade, prediction or inferred populations.
```
python3 -B -m unittest -v
python3 -B category_pairs.py < example.json
```
Maximum 128 distinct ASCII labels; count 0 through 999999999999. Exact rational text; no rounding, no external dependencies.
