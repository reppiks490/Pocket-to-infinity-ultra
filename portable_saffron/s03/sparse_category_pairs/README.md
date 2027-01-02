# Sparse category pair audit
Inspect explicit supplied count states and observed coverage. A subset result is conditional on observed counts only; a complete result is available only when every declared category count is observed. No missing count is treated as zero. Abstract counts only; never infer population measures.
```
python3 -B -m unittest -v
python3 -B sparse_pairs.py < example.json
```
