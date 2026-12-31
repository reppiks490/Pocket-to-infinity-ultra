# L09-E independent ECMAScript variable-capacity interval ledger

Pure async ES module using Web Crypto; fixed Node CLI. Exact L09-D mathematical and full receipt parity on supplied bounded integer metadata. No actual scheduling, external service, installation, browser qualification, trading or deployment.

`audit({window,intervals,schedule})` takes signed 32-bit integer half-open window, <=2000 unique bounded interval IDs with nonnegative signed-31-bit weight, <=2000 explicit nonoverlapping strictly positive spans within the window with nonnegative capacity. Touching endpoints never overlap; all simultaneous start/end updates apply before next segment. Capacity gaps are **unknown**, never assumed zero; unknown demand distinct from known capacity budget/overload/unused. Empty and zero-weight states distinguished. BigInt products/totals serialized exact decimal strings; bounded load/count/duration safe integers. Exact conservation and canonical SHA-256. Strict UTF-8 duplicate-key/integer token transport, 1 MiB input and 16 MiB output. API plain JSON data only; transport refuses decimal/exponent lexemes. Synthetic or authorized nonsensitive inputs; IDs emitted as declared. No inference of real resource availability.

From clean SHA-verified extraction:
```sh
sha256sum -c portable_lattice/l09/js-variable-capacity/SHA256SUMS
node --test portable_lattice/l09/js-variable-capacity/test_variable.mjs
node portable_lattice/l09/js-variable-capacity/cli.mjs < portable_lattice/l09/js-variable-capacity/example.json | cmp - portable_lattice/l09/js-variable-capacity/example.expected.json
python3 -I -B portable_lattice/l09/js-variable-capacity/parity.py | cmp - portable_lattice/l09/js-variable-capacity/parity.expected.json
```
Actual 5 Node methods, 133 complete exact positive reports from BOTH actual Node and pinned Python CLI subprocesses on identical raw bytes (plus original API oracle) (128 generated +5 fixed), 9 exact matching refusal CLI cases, 1271 independent direct-scan segment checks. Original L09-D fixture exact. Three pinned Python files reviewed and independently matched exact Git blobs at #125 a241bfac8c0035bdfe7aa10ba1f4cca38e86862e. Claim #1 8248193265. Python source only used by parity witness; JS standalone.
