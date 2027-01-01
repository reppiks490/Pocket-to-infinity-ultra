# Exact descriptive paired midrank agreement
For 1–64 supplied matched rational pairs, compute averaged ranks for ties, exact centered rank cross-product and squared magnitude with sign. Squared magnitude is not the signed coefficient; actual coefficient is sign times its square root. Constant rank and fewer than two pairs return unavailable. No significance, p-values, prediction, investing, physical/time interpretation or inferred pairs.
```
python3 -B rank_agreement.py <example.json
python3 -B -m unittest -v test_rank_agreement
```
