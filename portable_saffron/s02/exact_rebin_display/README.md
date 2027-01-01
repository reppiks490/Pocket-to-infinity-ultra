# Marginal rebin certified decimal display
Outward floor/ceiling bounds at 0–18 places never narrow exact range; residuals explicit. Nearest half-even/half-up display certified only if both finite exact endpoints round identically. Unbounded upper stays unavailable, never artificial cap. Exact rational model authoritative; no distribution or actual value inferred.

Run `python3 -B rebin_display.py < example.json`; tests `python3 -B -m unittest -v test_rebin_display`. Exact sibling rebin_bounds.py required.
