# Sparse exact abstract contrasts
Missing value states remain explicit. A zero weight makes its contribution exactly zero without inventing the input; observed nonzero-weight support is counted separately. Known subtotal is the sum of determined contributions, null if none. Full totals/absolute/cancellation require all contributions determined; zero absolute mass has no cancellation fraction. No imputation, fitting, people scoring, inference, prediction, finance/physical/time.
```
python3 -B sparse_linear_contrast.py <example.json
python3 -B -m unittest -v test_sparse_linear_contrast
```
