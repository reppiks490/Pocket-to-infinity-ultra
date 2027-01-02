# L10-F observed survey invitation flow (JS)

Pure ES module and fixed Node stdin CLI. Exact observed invitation/response-denominator accounting corresponding to root L10, not eligibility bounds or survey estimation. Three explicit eligibility groups and four response statuses; invitation partitions, reason counters, six exact ratio objects with original numerator/denominator and reduced Fraction-style string, denominator zero null. Uninvited records can only have none response. Excluded requires lowercase ASCII snake-case reason (1–64 chars); nonexcluded reason omitted or explicit null only. Unique nonblank IDs, max 128 UTF-8 bytes. No respondent IDs emitted, no population inference, no source completeness or eligibility imputation.

Fixed `{records}` envelope, 5000 records, 1 MiB raw UTF-8 strict duplicate decoded key rejection and numeric JSON values refused at every nesting level. API `report(records)` and `audit(request)` ordinary plain JSON data; no arbitrary executable objects. No provider, deployment, credentials or live data.

From verified clean source ZIP:
```sh
sha256sum -c portable_lattice/l10/js-flow/SHA256SUMS
node --test portable_lattice/l10/js-flow/test_flow.mjs
node portable_lattice/l10/js-flow/cli.mjs < portable_lattice/l10/js-flow/example.json | cmp - portable_lattice/l10/js-flow/example.expected.json
python3 -I -B portable_lattice/l10/js-flow/parity.py | cmp - portable_lattice/l10/js-flow/parity.expected.json
```
Actual 5 Node methods, 134 positive actual paired Python/Node CLIs and independent Fraction/count oracle (128 generated,6 fixed incl exact 5000 rows and 1MiB input). Full semantic parity, not whitespace byte-format equality (Python default spaces vs compact JS). 18 matching refusal cases nonzero exit and empty stdout; error text intentionally differs. Exact root #138 0ea43139d4ffad37a1821ca66667c57c797d04ca blob c04be7d289505f6c86545db117d8557c6eb651fe independently verified against original L20 source archive. Claim #1 8250111401.
