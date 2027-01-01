# Material planning literal workbook archive
Pinned exact material planner, typed CSV and literal XLSX writer. Authoritative CSV/JSON, contiguous literal workbooks with up to 127 data rows plus header, four parts at maximum 502 data rows (last 121). Values and Types sheets have text cells only, no formula execution, external references or actual Office import. Exact fractions and unknown states are preserved. Unsupported writer cell lengths over 256 characters or ambiguous Excel escape strings reject instead of silently truncating. CSV/JSON remain available under their own original limits. No prices or orders.

`python3 -B material_xlsx.py < example.json > workbooks.zip`
`python3 -B test_material_xlsx.py -v`

Synthetic/non-sensitive data, Python standard library. Full XML literal grids verified, no installed or actual Office runtime.
