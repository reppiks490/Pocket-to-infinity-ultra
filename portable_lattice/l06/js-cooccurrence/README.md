# L06-D portable three-state co-occurrence audit

Claim #1 comment 8249477289; immutable #124 head a4024b5a22f3b408e86e6ea65b172b8ba6fadd74. Exact root missingness.py Git blob 5480f583f5a1188ffa47b9cbc346a259677da936 SHA256 ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7, independently matched and full source read before execution. This is base L06 co-occurrence, not stratified L06-C or Saffron evidence.

Pure ES module report(request) and parseRequest(text); fixed Node stdin CLI. Full input order of selected columns retained, states MISSING/NULL/OBSERVED, lexically sorted distinct complete patterns, all ordered upper-triangle column-pair 3x3 exact matrices, missing breakdown and marginals. No input record values emitted (column names are intentionally present). Counts describe supplied rows only, not inferred data completeness or higher-order association from pairs. Independent witness: four rows of 3-column even parity and four rows of odd parity have identical pair matrices and marginals but different complete patterns; both actual CLI inputs independently checked.

Limits: 1MiB raw request, 1000 rows, 1..32 distinct selected columns, 128 fields per row and 128 combined selected/observed names, 128 UTF-8 bytes per name, 4096 UTF-8 bytes per text scalar, 1MiB combined canonical row bytes, safe signed integer magnitude <=2^53-1; no nested values, strict UTF-8, no duplicate JSON keys. All fields validated even unselected. Integer -0 lexeme normalizes to zero as exact root. Decimal/exponent lexemes explicitly refused in JS, including finite reals root accepts (four independently recorded intentional restricted-domain cases); no claim of full transport equivalence. Pure API takes parsed JSON-compatible integer-domain objects; lexical/byte transport policy applied by parser/CLI. 4MiB JS output cap. Whole semantic reports compared canonical JSON, raw stdout formatting and static refusal text differ. No source provider, browser/device adoption, external or arbitrary operations.

Run from ZIP root:
- node --test portable_lattice/l06/js-cooccurrence/test.mjs
- node portable_lattice/l06/js-cooccurrence/cli.mjs < portable_lattice/l06/js-cooccurrence/example.json | cmp - portable_lattice/l06/js-cooccurrence/example.expected.json
- python -B portable_lattice/l06/js-cooccurrence/parity.py | cmp - portable_lattice/l06/js-cooccurrence/receipt.json

163 accepted full-report comparisons and independent row oracle cases including 2088 individual pair matrices, 25 shared refusals, 4 restricted lexical differences, 192 paired labels; 30 permutation comparisons and one two-fixture higher-order witness included. 4 Node tests. All data synthetic. Per-case hashes preserve receipt evidence without emitting record values.
