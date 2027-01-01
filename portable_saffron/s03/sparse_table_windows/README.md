# Sparse exact table windows
Each cell is an explicit record: absent {}, null, blank, invalid, or observed exact rational. Every independent window reports counts, exact observed coverage, observed-only total and mean, complete total/mean only when all cells observed. No observation returns null (not zero); an observed zero remains distinct. Independent rounded-cell reconciliation is scoped to the observed subset. No imputation, physical, geographic, time or financial interpretation.
```
python3 -B sparse_table_window.py <example.json
python3 -B -m unittest -v test_sparse_table_window
```
Pinned S01/S02 dependencies included.
