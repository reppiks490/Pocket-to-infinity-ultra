# Literal polynomial node workbook
Pinned #824 typed ledger + original literal writer. Max 96 data rows x13 columns, one workbook, repeated literal header and type sheet; no formulas or external links. Deterministic ZIP with CSV, exact JSON, manifest, workbook. Python standard library: python3 -B poly_xlsx.py <example.json > workbooks.zip; python3 -B -m unittest -v. Three test methods and three refusals, exact XML cells and type values, CRC, deterministic bytes. Tested rational x^11 maximum and missing/unavailable query. 64KiB input limit, XML/literal cell writer refuses unsupported values; no Office/native/browser execution or predictive claim. S19 package, integration review.
c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0  literal_allocation_xlsx.py
90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b  poly_coverage.py
bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5  poly_csv.py
db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf  poly_interp.py
303bd0ca008651d5c90dce7b27ba08d2b4d49621185dc7577cc3634088fb2eeb  poly_xlsx.py
2dbd41ae628ca4339a4db9a29d319f40b1cf32e91eab64c191d96c4d1da01568  test_xlsx.py
87001d651bd18e6f392d50981fa1934b6c5760c29dc5fd31b530c2e0e618b258  example-workbooks.zip
33cd12d228420aaa3dd3ffaa9573b7d6de4d47fa5220619bb06be93e39312633  example.json
4749cbd698312ed8b2603c16e9a053eb4c74f5fd3aff482765fddcb966db106c  example.manifest.json
