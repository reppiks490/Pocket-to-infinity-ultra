# Exact score threshold vs display rounding
Offline synthetic point arithmetic; not a real gradebook or official grading policy. Explicit earned integer points, positive maximum points (≤10^12), threshold percentage decimal string 0..100, display places 0..6, and half-even/half-up mode. Exact fraction determines threshold; rounded display is compared separately and a disagreement flag identifies false appearance. Example 89.995% displays 90.00% but misses the exact 90% threshold. No official grades, student records, automatic scoring, external access or inference.

`python3 -B score_round.py < example.json`
`python3 -B test_score_round.py -v`
