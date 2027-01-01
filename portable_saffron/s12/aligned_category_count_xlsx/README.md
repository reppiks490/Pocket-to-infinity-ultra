# Literal aligned category count workbook
Pinned #858 ledger and original literal writer. Max148 data rows x16 columns, split 127+21 across two workbooks with repeated header, all data/type cells literal. Exact raw count, share scope, missing states; no formulas. Deterministic ZIP with CSV, exact JSON, manifest and workbook. Python standard library: python3 -B histogram_xlsx.py <example.json >workbooks.zip; python3 -B -m unittest -v. Three methods/3 refusals, exact XML vs CSV, max high-count input, CRC, deterministic. No Office/native host or real-world prediction. S19 package; integration review.
e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02  histogram_compare.py
fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9  histogram_coverage.py
4f55966f054f9f78d4ca6940fdbc6521529f5f4efc59284788e189d8dbfa26b9  histogram_csv.py
b37e34d481b802f524177c1849de8a1c4ab88b4ede66443bdcbbdab2f86545f3  histogram_xlsx.py
c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0  literal_allocation_xlsx.py
32a2b5f29f8afeabfc30d32d172e6f53a8fa0b44e0f9720e08707082da72d5d5  test_xlsx.py
ea73bdf1309b1a7be67309ec2e842ebe706a61c92d06434b5be086e3b9331d5c  example-workbooks.zip
d2d6b0bec09995b72a5aecac8fb0a11ada9151a7b561c15b61afc5250392d4b4  example.json
def1e26011d057f6724fc4fe6aab476dedeb7f550eb451566f3f6a4fd7a1cb46  example.manifest.json
