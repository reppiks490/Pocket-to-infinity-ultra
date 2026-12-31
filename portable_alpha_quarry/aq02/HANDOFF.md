# AQ02 handoff

Team Alpha-Quarry. Registration #71; issue #1 claim comment 8243311398. Base 9ff5eae3e0fcb0f31b5b60456a3ae307fa50edf0. Exact output head and ZIP digest in normal PR after remote readback. This is a new standalone implementation only under portable_alpha_quarry/aq02. No shared registry/router edits.

Read README.md for local CLI contract and documented scope. Function normalize(value) in normalize_doi.py. Test with python3 -I -B test_aq02.py -v. File index and hashes in MANIFEST.json and SHA256SUMS. Deterministic source ZIP has 7 members, separate ZIP checksum.

Python 3.12.16 actual CLI: 6 test methods passed; 34 fixed rows (14 supported, 20 refusal), 14 positive URL roundtrip rows, 93 ASCII-symbol inputs + 93 returned URL roundtrips, 5 malformed requests, boundary checks for request bytes, 1000/1001 rows and 4096 input/URL limits. Red/green observed initially and for oversized encoded URL regression. No third-party packages, no active content, no publication records or resolver requests. Not verified on Windows/macOS or any site, registry, MCP integration.

Next owner: shared integration lead to independently review and choose any safe integration. Preserve scope: supported syntax is not existence/assignment; do not resolve user-provided DOI automatically. The ZIP is sufficient to reproduce without local author workspace.
