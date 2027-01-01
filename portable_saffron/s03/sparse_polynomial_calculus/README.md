# Sparse formal polynomial calculus
Optional coefficient values are recorded literally, with absent/null/blank/invalid/observed identity. Unknown coefficients may contribute exact zero only when the corresponding linear functional weight is exactly zero. Report known subtotal separately, full scalar only if no influential unknown remains; e.g. symmetric integration cancels unknown odd powers, derivative ignores unknown constant. No imputation or inferred actual polynomial. Exact arithmetic, no physical/time or consequential use.

Run `python3 -B sparse_calculus.py < example.json`; tests `python3 -B -m unittest -v test_sparse_calculus`. Exact sibling modules polynomial_calculus.py and calculus_display.py required.
