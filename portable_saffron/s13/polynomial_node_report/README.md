# Polynomial node and query report
Pinned S08 #824 exact literal CSV. Passive HTML provides every source node, coefficient, requested query and typed state, plus ordinal query status tiles (N node, I interpolated, O outside, ? unavailable). No curve or inferred numeric axis, no forecast, unavailable stays explicit. Complete and sparse fixtures. Python standard library: python3 -B poly_report.py <example.json > example.html; python3 -B -m unittest -v. 3 tests passed incl 96x13 max exact HTMLParser ledger, 64 tiles, markup escaped/oversize refused. No browser/accessibility/Office execution. S14/S16 check static geometry/tokens; integration review.
90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b  poly_coverage.py
bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5  poly_csv.py
db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf  poly_interp.py
cc88e59ba10823ba1b133b913ffea4f49a9ed31dbce3b91db3637a8d55d11428  poly_report.py
d4bd3f3da09d6085e704ec27b89f4b5ae258d3a413f32c1da43b34ab2c4b74aa  test_report.py
a52d687a6c35d85f7433dceb033038fbbb67a852caaaca4466e03425a77fb221  complete.json
33cd12d228420aaa3dd3ffaa9573b7d6de4d47fa5220619bb06be93e39312633  example.json
d6f8fa0a8a731ac772f478bec546e5180732b84451cdd515a8eda911374c7de2  complete.html
86d6cd14338535ca461afd236c23555bf26b68e171067ddff7a8868ec4002479  example.html
