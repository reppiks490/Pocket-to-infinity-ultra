# Synthetic weighted score coverage CSV
Exact corrected weighted-score audit plus ordered 13-column UTF-8 CRLF grid, 20 policy/summary/digest rows plus up to 500 item rows. Unknown score fields blank, not zero. Literal JSON prefix distinguishes absent/missing/null/blank/invalid/zero, and exact percentages and display-only rounding decisions remain separate. Aggregate fractions have the original 1000-digit numerator/denominator bound; oversized inputs are explicitly refused without approximation. Digest identifies canonical result only, not authenticity. No formula evaluation, official grade, real student records, external service or installed host.

`python3 -B score_csv.py < example.json > output.csv`
`python3 -B test_score_csv.py -v`
