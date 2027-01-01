# Synthetic weighted score coverage
Explicit positive item weights, maximum integer points and up to 500 caller-declared unique IDs; observations have supplied earned integer points or explicit missing state. No real student records, gradebook, grading policy or automatic scoring. Distinguishes absent, missing, null, blank, invalid and observed zero. Observed score is normalized only by observed weights. Total coverage is observed weight / total declared weight, not observed item count. Lower/upper exact possible percentage bounds assume unknown items can take any score from zero to their maximum; these are mathematical scenario bounds, not imputations, predictions or official grades. Exact aggregate percentage fractions are bounded to 1000 digits per numerator/denominator; overly precise aggregate requests are refused explicitly before serialization, never silently approximated. The 500-item count limit is conditional on this rational-output bound. Exact threshold state follows full interval; no-items returns null. The observed display rounding diagnostic is separate.

`python3 -B score_coverage.py < example.json`
`python3 -B test_score_coverage.py -v`

Example 2/6 items observed, 5/12 weight coverage, observed 60%, full range 25% to 250/3%; illustrative threshold 70% unresolved. Python standard library. No external access.
