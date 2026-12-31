# Saffron S05 — rational influence adapter

A bounded companion for the existing exact weighted-influence tool. In addition to ordinary decimal strings, it accepts explicit integer fractions such as "5/18" (not formulas). It calculates separate common integer scales for values and weights, passes only the exact integer strings to the pinned original weighted-influence core, then reverses the scales in mean, leave-one-out and weight totals. Shares, ESS and concentration remain dimensionless. It returns both source and transformed input SHA-256 and both scales.

```sh
python3 rational_influence.py < example-input.json > output.json
python3 -m unittest -v test_rational.py
```

Place the included exact `saffron_weighted_influence.py` beside the adapter. It is the project-owned source mirrored in v11 main 68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9, SHA-256 b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4. The adapter refuses a missing/mismatched file instead of executing it. It can handle at most 64 rows, numerator/denominator and scaled integer magnitude at most 18 digits, decimal fractional precision at most 12, and common denominator at most 18 digits. Scales above these bounds are refused rather than rounded. Weights nonnegative, positive total required. No arbitrary expressions, formulas, predictive inference, investment advice or unit-type inference.

Example 5/18 and 1/2 with weights 1/3 and 2/3: weighted mean 23/54, ESS 9/5, exact per-row influence. Python 3.12.16, 9 CLI unit methods after actual missing-script red, independent Fraction oracle for all 64 removals. Local standalone only, not registered, installed or deployed. Source provenance: original Saffron companion and exact prior project-owned core; repository license not independently confirmed.
