# Literal anchor coverage CSV

Typed long-form summary of #583: metadata, note rows, tag rows and all note-by-tag count cells. Preserves exact literal labels, including Unicode, quotes and commas; all data cells use s:/i:/n: prefixes. Zero anchor means no supplied anchor, not topic absence. Original notes and anchor quotes remain authoritative in full JSON; this CSV does not reconstruct omitted source bodies or quotes. Canonical full coverage digest and per-note source SHA retained. Verify canonical export against the supplied original JSON; no arbitrary edits or formula evaluation. UTF-8 CRLF.

Python 3.12 standard library: `python3 tag_coverage_csv.py < example.json > out.csv`; `python3 -m unittest test_tag_csv.py`. Bounds from #583, 64x64 matrix and 256 anchors; 14 columns. No semantic inference, actual spreadsheet app or host claim.
