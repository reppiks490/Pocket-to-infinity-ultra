# L05-F portable single-snapshot revision sequence audit

Claim #1 comment 8250019231; exact #111 head 8b9c40b9071e9348550e3e3a909b52ad32373766. Exact root revision_audit.py Git blob 4eac213dc3d6184688b74c96226310ffaf300994 SHA256 d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5 independently matched and source fully reviewed. This standalone single-snapshot base audit differs from L05-D two-snapshot continuity; no cross-snapshot comparison.

Pure ES module audit(request) and parseRequest(text); fixed Node stdin CLI. Explicit inclusive windows or observed-end mode (start 1, end last supplied event per entity); explicit null refused. Compact inclusive missing ranges, exact identical event multiplicity, global revision-ID conflicts and coordinate conflicts retained, deterministic codepoint/sequence ordering. Repeated digest and return-to-prior digest only in contiguous unambiguous runs; gap and either conflict reset proof. Max 2^53-1 sequence supported without enumerating gaps. Reports supplied evidence metadata only, no raw dataset payload, authenticity, deletion, truth or completeness inference.

Bounds: 4MiB raw input, 10000 events and 10000 windows, nonblank IDs <=256 Unicode codepoints (not bytes), valid Unicode, exact lower-case 64-hex payload digest, positive safe integer sequences, strictly validated object shape, no duplicate JSON keys, decimal/exponent/nonfinite values refused, explicit windows unique and event membership required. Pure API expects parsed JSON-compatible values; lexical/byte policy on CLI/parser. Output cap 32MiB. Full canonical semantic root reports and generic refusal results matched in tested cases; stdout formatting differences separately hashed, no blanket malformed parser precedence claim.

From source ZIP root:
- node --test portable_lattice/l05/js-sequence/test.mjs
- node portable_lattice/l05/js-sequence/cli.mjs < portable_lattice/l05/js-sequence/example.json | cmp - portable_lattice/l05/js-sequence/example.expected.json
- python -B portable_lattice/l05/js-sequence/parity.py | cmp - portable_lattice/l05/js-sequence/receipt.json

190 paired actual Python/Node CLI cases:164 accepted full report parity and independent oracle cases (10587 entity reports),26 shared refusal matches,30 permutations. Independent compact range complement and backward scanning within unambiguous contiguous runs checks repeats/reversions, duplicate and global identity evidence, conservation. Boundaries max event/window count, max sequence and adjacent final values, empty explicit windows, max ID codepoints, 4MiB exact input. Four Node tests. Synthetic offline; no installs, arbitrary dispatch, external sources, browser/device, deployment, or GitHub writes.
