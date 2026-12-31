# P05 exact rational dot product

A new benign local numerical candidate, distinct from the existing approximate `math.dot` and `math.rational_sum_exact`. Two equal-length arrays of 1–32 rational pairs, each numerator and positive denominator represented as canonical integer strings with magnitude ≤1e9; returns a canonical reduced exact fraction and number of terms. No expression evaluator, network, files, hardware or provider access. Useful for mathematical examples and exact numerical checks; no high-stakes application claims.

Independent common-denominator oracle fixtures: 204 valid cases (including exact cancellation and maximum length), 15 refusal cases. Actual Node and Python tests both executed and passed. Run `node test-rational-dot.mjs` and `python test_rational_dot.py`. Fixtures include only original synthetic numbers. Not registered in live Pocket; release lead should independently replay and compare route overlap before any admission.
