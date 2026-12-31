# Saffron S08 — roundtrip-qualified coverage CSV

Use this standalone companion when a CSV must be accepted by the existing typed inverse. It validates and compacts the specific S06 project-coverage JSON, produces inert CRLF CSV, checks the CSV size against the inverse's 262,144-byte cap, actually reconstructs it, and releases the CSV only if the typed receipt matches. Ordinary Unicode labels preserved. No formula evaluation, arbitrary input formats or spreadsheet UI.

```sh
python3 roundtrip_csv.py < example-input.json > output.csv
python3 -m unittest -v test_roundtrip.py
```

The three exact included sibling dependencies are corrected #413 compact adapter (03e7e7186122b420fb2a1ac7dd8b4d3d0124de5c), #391 exporter (58ea95902739390b0bbc2acfbcc325ce1ee2631c) and #393 inverse (d2032523cb5e8d9c377c10bda9e4092ddcd00c17). All hashes checked before fixed invocations. No arbitrary execution or dependency install. All remain unchanged.

Actual 24-span Unicode producer boundary: labels with 109 emoji each compact to 258,306 B, exported 260,883 B, inverse accepts. With 110 emoji each compact 260,610 B, exporter 263,187 B, inverse refuses. With 111 emoji each compactor refuses. The companion explicitly refuses the 110 case with empty stdout rather than releasing an un-reimportable CSV. Use compact JSON or reduce source scope; do not raise limits. This is source syntax and semantic consistency only, not source digest authentication, installed host, spreadsheet behavior or deployment. Python 3.12.16; five CLI tests after red, including topology and near-cap success/failure. Exact source provenance project-owned prior Saffron modules; no new license claim.
