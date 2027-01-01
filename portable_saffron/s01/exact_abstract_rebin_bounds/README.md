# Exact marginal rebin bounds
Supplied nonnegative rational masses over half-open source bins and new target edges covering exactly the same domain. Compute marginal attainable lower/upper per target without assuming distribution inside source bins; full exact only when bounds agree. All individual extrema are NOT asserted jointly attainable. No actual values inferred. Up to32 bins per side, explicit rational string bounds, ordinary abstract data only.

Run `python3 -B rebin_bounds.py < example.json`; tests `python3 -B -m unittest -v test_rebin_bounds`. Standard library only.
