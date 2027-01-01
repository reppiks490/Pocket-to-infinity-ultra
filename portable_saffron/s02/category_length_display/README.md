# Exact category length display
Supplied nonnegative rational lengths; round the exact total by declared half-even or half-up and allocate displayed remainder by largest fraction, ties by ASCII ID. Does not infer lengths, change exact values, or certify that inputs really partition a domain. 1–64 unique simple IDs, 0–12 places, 12-digit rational components. Independent rounded values and residuals remain explicit. Abstract synthetic ordinary data only.

Run `python3 -B category_length_display.py < example.json`; tests `python3 -B -m unittest -v test_category_length_display`. No external dependencies.
