# Sparse matrix rounding coverage
Pinned #836 two-way solver. Explicit declared columns plus indexed sparse row records, absent/null/blank/invalid/observed zero distinctly kept. Exact known row/column and grand subtotals, true zero versus no observation; full margin null unless complete. Call solver only for full matrix; infeasible remains explicit. Targets are caller-provided abstract worksheet totals, never decision or financial allocation. Python standard library: python3 -B matrix_coverage.py <example.json; python3 -B -m unittest -v. Four methods/three schema refusals, complete feasible/infeasible, max64 cells. Exact source/readback and example replay. S08 typed ledger and S05 oracle; integration review.
330d5965fd1ab363f97642bc98ee536a30af4bbca05b267fcd43f4e2acc73dcf  matrix_coverage.py
199d634360f77fc6abc2756765d21f032467619d1d364d9da4d0dc7c1a70506e  matrix_round.py
0b34c9049bfa02165fe51405ebcfd802704a746b8a81d288ad821d790b22c8a2  test_coverage.py
f623aab0270b8031e5670ae1669808112ce9c4d139c588d9997fae376a791c73  example.expected.json
0e500823284628d167bc605479ff8ddf1be6ae36c5538d359ab4712e2076efba  example.json
