# Typed two-way matrix rounding CSV
Exact #838 sparse coverage and #836 solver, literal UTF8 quoted CRLF. Distinguishes raw absent/null/blank/invalid/observed zero; exact vs known subtotal, target, rounded and signed errors only for feasible solution. Explicit infeasible versus incomplete. 81 rows x14 columns at 8x8 max. Python standard library: python3 -B matrix_csv.py <example.json >result.csv; python3 -B -m unittest -v. Four tests, oversize refusal, maximum and Unicode/raw controls. No spreadsheet evaluation, financial or real-world allocation claim. S09/S12 consume; integration review.
330d5965fd1ab363f97642bc98ee536a30af4bbca05b267fcd43f4e2acc73dcf  matrix_coverage.py
92ec2104d6be75e41ee5ecc49ff5fa8bb6cd607f3811c3277a7bc5a391539207  matrix_csv.py
199d634360f77fc6abc2756765d21f032467619d1d364d9da4d0dc7c1a70506e  matrix_round.py
07da34ab24748a265b31c3f644883720f0c4c5d3f3fea30d27787b81b3459a28  test_csv.py
860b43d0d82f00733844c17a48d56fb5148b6f4eecf9f403de94a5b5d253dbde  example.csv
0e500823284628d167bc605479ff8ddf1be6ae36c5538d359ab4712e2076efba  example.json
