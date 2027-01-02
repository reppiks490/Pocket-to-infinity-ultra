# Budget-aware literal dispersion workbook
The previous row-only partition failed for the tested full-range distinct-denominator inputs: the existing reviewed builder also limits total literal text per sheet to 250,000 UTF-16 units. This candidate respects that limit and 127 data rows plus header, preserving all cells. It does not raise any builder limits, truncate, or change the old source. Per-cell 4096-unit limit stays intact.
```
python3 -B -m unittest -v
python3 -B large_xlsx.py
python3 -B dispersion_xlsx_budgeted.py < example.json > workbook.zip
```
Full fixed fixture 89+57, sparse 121+25. Old generator fails both; corrected candidate verifies typed XML and exact CSV, not actual Excel/browser/install. Source and fixture provenance through the reviewed repository branches.
