# L07-F exact typed single-snapshot foreign-key audit (JS)

Pure ES module and fixed Node stdin CLI. Recomputes the reviewed original ordered FK report, not the separate before/after impact tool. Keys use exact lexical JSON type tags: boolean, portable integer, finite binary64 real, string. Signed real zero preserved by big-endian DataView raw binary64 bits; lexical integer -0 normalizes to 0. Real decimal/exponent tokens undergo host binary64 conversion; tested adjacent, subnormal and underflow examples, **not** blanket cross-host real-boundary certification. Do not preparse input with JSON.parse: API is `audit(decode(Uint8Array))`, lexical numeric tags are internal; ordinary JS numbers refused to avoid lost lexical identity.

Limits: 4 MiB raw UTF-8, 10,000 parents and children each, 64 fields per row, 16 distinct nonblank ordered key fields, 256 Unicode codepoints field names, 4096 codepoints string payloads, exact safe integers and finite real. Strict duplicate decoded-key rejection, invalid UTF-8, nested values, invalid Unicode and malformed ignored payload all refused. Missing and explicit null positions preserved; absent takes precedence when both. Duplicate group IDs by first parent occurrence, child statuses valid/orphan/ambiguous/absent/null, exact counts. No row payload emitted, no join, row mutation, source completeness or identity inference, no external data, credential, deployment, browser qualification or arbitrary dispatch.

From clean extraction:
```sh
sha256sum -c portable_lattice/l07/js-fk/SHA256SUMS
node --test portable_lattice/l07/js-fk/test_fk.mjs
node portable_lattice/l07/js-fk/cli.mjs < portable_lattice/l07/js-fk/example.json | cmp - portable_lattice/l07/js-fk/example.expected.json
python3 -I -B portable_lattice/l07/js-fk/parity.py | cmp - portable_lattice/l07/js-fk/parity.expected.json
```
Actual 5 Node methods, 137 actual paired Python and Node CLI positives (128 generated +9 fixed), 16 exact matching refusal cases. Independent direct-scan typed key oracle uses Python struct.pack('>d') for exact binary64 identity, checks complete report. Boundary 10,000 rows each, 64 fields, 16 keys, maximum string limits, signed-zero, adjacent floats, underflow tested. Original root FK file verified exact Git blob #123 10871dacdb9c5c852fbf583176a2f7edbc06f90b and original L20 archive. Claim #1 8250043205.
