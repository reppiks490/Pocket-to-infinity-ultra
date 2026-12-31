# L09-G portable unweighted interval conflict/conservation ledger

Claim #1 comment 8250101913; exact #125 head 28b180a02e437465effb34b64914ee9e785c8dce. Exact root interval_ledger.py Git blob a7d0f73e66c06206987357a5f4493b047e4a4299 SHA256 8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309 independently matched and full source reviewed. This is base unweighted ledger, not weighted/variable capacity or native route qualification.

Pure ES module analyze(request), parseRequest(text); fixed Node stdin CLI. Explicit half-open signed 32-bit integer window and intervals, zero length versus outside distinction, raw/clipped/inside/outside duration accounting, exact elementary segments with first eight codepoint-sorted active ID witnesses and omitted count, touching endpoints nonoverlapping, gap/union/double-covered duration, concurrency histogram and exact multiplicity conservation. No resource scheduling, measured capacity, source completeness or real-world interval inference.

Limits match root valid domain: 1MiB raw input, <=2000 intervals, signed endpoints -2147483648..2147483647, nonblank unique IDs <=128 UTF-8 bytes, valid Unicode, strict integer token length <=11, duplicate JSON keys and decimals/exponents/nonfinite refused. Integer -0 normalized as root. Exact Number arithmetic is safe because max 2000*(2^32-1)<2^53. Pure API expects parsed JSON-compatible input; byte and lexical bounds on CLI/parser. Full canonical semantic reports and generic refusal results matched tested cases; raw formatting difference preserved, no blanket malformed parser precedence claim.

From source ZIP root:
- node --test portable_lattice/l09/js-interval/test.mjs
- node portable_lattice/l09/js-interval/cli.mjs < portable_lattice/l09/js-interval/example.json | cmp - portable_lattice/l09/js-interval/example.expected.json
- python -B portable_lattice/l09/js-interval/parity.py | cmp - portable_lattice/l09/js-interval/receipt.json

185 actual paired Python/Node cases: 162 accepted full report parity and independent elementary original-interval scan oracles across 4897 elementary spans, 159 tiny independent integer-unit brute cases, 23 refusals, 30 permutations; 4 Node tests. Max 2000 overlapping intervals at signed extremes, 2000 separated intervals, exact 1MiB input, witness cap, zero window, negative zero, Unicode, rejection boundaries. Synthetic offline only; no source changes, installs, network, browser/device, deployment or GitHub writes.
