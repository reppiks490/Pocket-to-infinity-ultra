# L07-D JS parent snapshot foreign-key impact
Pure ES module; fixed Node stdin JSON CLI with strict duplicate keys, fatal UTF8, 4 MiB bounded raw/canonical input, 10,000 rows each, max 64 flat fields, 16 ordered unique key fields, 256 codepoint keys and 4096 codepoint strings, strict UTF-8-valid scalar string. Portable subset is null/bool/string/safe signed integers (JSON integer tokens only, negative zero expressly refused). Float/exponent lexemes refused in CLI; direct JS API accepts only safe mathematical integers because original JSON lexemes are unavailable in objects. No float parity claim. Literal typed composite identity, absent before null, exact ordered parent and child index witnesses, duplicate grouping, full transition matrix and changed indices. Shared mathematical receipt projection matches original Python L07-B excluding source/input and result hashes from Python. No joins, data mutation, cascade, provider, network, actual database policy, completeness or browser/device proof. Synthetic only.
Original exact pinned L07-B producer fb95d31feb5728915485d4c110a335bae2a2c64e; PR123 E09 head 9772e958b3ffd1fcd74f476e71319e767278e552; main d83b2d5cfa0290192e9f01f77d5820ea4816b1af; L07-B source ZIP ded7cd2963c32e4d8c6e2c13a9b8a68831ff764fd96bb0e56573ffccb319463c. Claim #1 comment 8247240083.
From extracted root:
```
node portable_lattice/l07/js-impact/cli.mjs < portable_lattice/l07/js-impact/example.json
PYTHONDONTWRITEBYTECODE=1 python -B portable_lattice/l07/js-impact/test_parity.py
```
Four methods, 117 actual paired valid Node/Python CLI cases (110 generated + 6 boundary + sample), 12 paired invalid cases and 4 explicit unsupported numeric token cases. Independent brute typed match oracle for every valid request. Fixture exact output.
