# Typed material planning CSV
Exact reviewed material pack/coverage modules plus a fixed 15-column UTF-8 CRLF grid (max 502 data rows). Summary and digest records precede the sorted material rows. Explicit literal JSON prefix retains raw supplied stock type, including null, empty, zero, false and invalid text; missing vs absent are separately labeled. Unplanned rows have no pack count, shortfall or surplus. Quantities exact rational strings; no rounding, formula evaluation or actual spreadsheet import. Known pack count only covers valid planned items, not unknowns. The digest is canonical result identity, not input authenticity.

`python3 -B material_csv.py < example.json > plan.csv`
`python3 -B test_material_csv.py -v`

Offline, synthetic or authorized non-sensitive input; no actual orders or prices.
