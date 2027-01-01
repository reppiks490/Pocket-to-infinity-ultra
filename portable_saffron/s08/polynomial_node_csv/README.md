# Typed polynomial node CSV ledger
Exact #821 sparse receipt. Literal quoted UTF-8/CRLF, raw json: prefix to preserve absent/null/blank/invalid/observed zero, ordered source nodes, Newton coefficients paired with sorted nodes, explicit query status and original query raw even when unavailable. Known subset not full; no extrapolation or physical/forecast claim. Python standard library: python3 -B poly_csv.py <example.json > result.csv; python3 -B -m unittest -v. Four methods passed, oversize refusal, 12 nodes/64 query bound, unavailable queries preserved. No spreadsheet formula execution. S09/S12 consume; integration review.
90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b  poly_coverage.py
bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5  poly_csv.py
db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf  poly_interp.py
33ff38f170b53e36b3def4a36d84053789a5f99cc299e9b639d48aa44f8e3d81  test_csv.py
571bebde09682f33303eebee008877f727f35e56c037eaeaf5dd536fa4a4ee47  example.csv
33cd12d228420aaa3dd3ffaa9573b7d6de4d47fa5220619bb06be93e39312633  example.json
