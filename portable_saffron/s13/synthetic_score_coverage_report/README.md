# Synthetic weighted score report
Static HTML on corrected explicit score coverage. Four metrics, mathematical threshold state, exact lower/upper interval as text and an original bounded SVG with outward-rounded drawing positions plus labeled threshold marker. Approximate geometry is not the exact numeric result. A circular marker makes collapsed point intervals visible in source geometry. Threshold stroke has a white outline to contrast against the teal interval, with dark center against the light track. 500 maximum item rows, literal supplied values, exact vs displayed percentages, disagreement flags; unknown items not imputed. Portable, offline, synthetic only, no gradebook or real grading decision. Labeled scroll area, no scripts or external assets; actual browser viewport, accessibility and physical print not certified.

`python3 -B render_score.py < example.json > report.html`
`python3 -B test_score_report.py -v`
