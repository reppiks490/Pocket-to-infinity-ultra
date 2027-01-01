# Sparse abstract weighted range coverage
Declare 1–64 IDs and provide optional independent closed value/weight boxes. Separate absent, null, blank, invalid and observed. True zero weights stay observed. Observed possible weighted mean is conditional on positive total; undefined if all weights zero, no observation is null. Complete range is unknown with any missing label; no imputation or actual inferred mean. Synthetic non-sensitive abstract quantities only.
Run `python3 -B sparse_weighted.py < example.json`; tests `python3 -B -m unittest -v`.
