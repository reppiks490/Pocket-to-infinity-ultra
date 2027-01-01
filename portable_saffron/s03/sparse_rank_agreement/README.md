# Sparse descriptive paired midrank agreement
Explicit x/y states absent/null/blank/invalid/observed. Both values must be valid rational strings to qualify as a complete pair. Ranks re-computed on complete pairs, original source indices preserved. The subset coefficient is descriptive only; full squared magnitude/sign only when all pairs complete. No imputation, inference, prediction or physical/time/financial use.
```
python3 -B sparse_rank_agreement.py <example.json
python3 -B -m unittest -v test_sparse_rank_agreement
```
