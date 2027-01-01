# Sparse aligned category-count coverage
Pinned #853. Declared categories and explicit missing/invalid/blank/null/observed zero states, independent observed side totals and paired denominator. Report paired-known normalized composition only when both selected totals positive, separately renormalized; full null unless every category paired and totals positive. No assumption of missing zero, no prediction. Python standard library: python3 -B histogram_coverage.py <example.json; python3 -B -m unittest -v. Four methods, three schema refusals, max128 categories, true zero and zero total explicit. Exact source/replay. S05 and S08 consume; integration review.
e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02  histogram_compare.py
fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9  histogram_coverage.py
6a7d4291bbef9549db1c23b3429c62d64f6019dce02c40f972977921d0fc04cb  test_coverage.py
218dbd6d690f893aa0d2e63abfaa61c23b480207b887d49cdec6281ae919c21f  example.expected.json
d2d6b0bec09995b72a5aecac8fb0a11ada9151a7b561c15b61afc5250392d4b4  example.json
