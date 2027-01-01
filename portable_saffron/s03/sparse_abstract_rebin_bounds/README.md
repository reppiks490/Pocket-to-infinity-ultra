# Sparse marginal rebin bounds
An optional nonnegative source mass value can be absent/null/blank/invalid/observed. Unknown mass has no finite upper bound; total mass unavailable if any unknown. Lower bound attainable under zero possible missing mass but never imputed as actual. Known-only contributions and full target bounds are separate; possible unknown sources make upper unbounded; unrelated exact zero remains exact. No joint extrema claim, actual distribution, physical/time or financial use.

Run `python3 -B sparse_rebin.py < example.json`; tests `python3 -B -m unittest -v test_sparse_rebin`. Requires exact rebin_bounds.py and rebin_display.py.
