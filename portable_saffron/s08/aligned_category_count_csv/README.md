# Typed aligned category count CSV
Pinned #855. Literal quoted UTF8 CRLF, declared ID row, raw JSON-prefixed missing/invalid/observed zero types, observed total vs complete, paired subset renormalized only, shares/difference only where comparison available. Raw overlap/Jaccard distinct from normalized TV. Max148x16 rows/columns. Python standard library: python3 -B histogram_csv.py <example.json > result.csv; python3 -B -m unittest -v. Four methods, oversize refusal, Unicode/quoted raw, 128 max, unavailable stays blank. No spreadsheet execution or prediction. S09/S12 consume; integration review.
e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02  histogram_compare.py
fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9  histogram_coverage.py
4f55966f054f9f78d4ca6940fdbc6521529f5f4efc59284788e189d8dbfa26b9  histogram_csv.py
263cf6db14783fd1cde3a92515d89bdc3206b470842995af9f1bdd16b8d9b2b8  test_csv.py
a3f2a0f10e1595e21802f49b9f9f9ccee6dfaa34558825e1b66d4257accb75b1  example.csv
d2d6b0bec09995b72a5aecac8fb0a11ada9151a7b561c15b61afc5250392d4b4  example.json
