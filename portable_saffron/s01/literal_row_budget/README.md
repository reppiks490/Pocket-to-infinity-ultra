# Exact contiguous literal-row budget planner
Given measured nonnegative UTF-16 unit counts per row and repeated header cost, split rows without reordering into minimum contiguous parts under both limits. Limits may be reduced but never raised above the reviewed builder's 127 data rows and 250000 literal units. 1–512 rows; 32*4096 per-row upper aggregate. This plans counts only, not cell validity or Office behavior.
```
python3 -B -m unittest -v
python3 -B row_budget.py < example.json
```
