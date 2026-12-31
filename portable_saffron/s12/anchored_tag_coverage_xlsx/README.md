# Literal anchored-tag coverage workbook bundle

Generate numbered, original literal XLSX parts from supplied JSON notes/anchors. Full coverage JSON and typed CSV retained with manifest and exact checksums. Every workbook value and parallel type grid cell is literal text, not a calculated formula. Max4234 data rows require 34 parts of127 data rows+header; final43. Prior source bounds, raw UTF8 JSON <=4 MB. No semantic inference or source authenticity claim, no reconstruction of omitted source bodies. Actual spreadsheet app or installed host not tested.

Python 3.12 standard library. `python3 tag_coverage_xlsx.py < example.json > example-workbooks.zip`; `python3 -m unittest test_tag_xlsx.py`. Generated private sample SHA bd4c7fdf0eb67ddc8ed9abc83dde77615a39c5e552f8cd8cafce49090f239414. Public source/manifest only. Exact #585 and v15 literal workbook implementation. Ambiguous Excel escape sequences refused rather than rewritten.
