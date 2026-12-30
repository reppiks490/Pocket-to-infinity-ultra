# Typed table transformations in Pocket

## Source and reconciliation

The six fixed transformation workers arrived in main commit
`60d09f5ad59f1548ddcb401873dfd6b202424eb4` and are preserved in this branch's
merge commit `f5fddc21b4cabf247b24de689221faef9ac5c5d7`. They are first-party
bounded algorithms with synthetic examples; their provenance notes no copied
third-party source. They use CPython's standard library and do not read files,
use the network, execute expressions or make external changes.

Pocket registers all six with explicit input and output types, includes
reviewable examples for each, and composes them in the `typed_table_review`
recipe. The example flow
[`examples/orbit-transform.json`](../examples/orbit-transform.json) filters
and stably sorts a typed table, derives a numeric column, calculates grouped
running and rolling results, and checks missing and duplicate keys. The inputs
include a null value and zero denominator; the example's explicit `null`
policy reports the zero instead of aborting. Setting the policy to `refuse`
fails the derive step and returns no partial result.

The merged worker pack now contains 226 fixed local operations. The Orbit
catalog contains 264 local IDs, including one study; W08 adds 1,089 distinct
local IDs and shares four names, for 1,353 total. The 6 table transformations
are part of the current main source, not new T-013 IDs. The six PNG routes
were already present in the 207-operation base. Six abstract diagram tools
and seven text/math utilities were added by later main commits and registered
in Orbit with contracts, examples and two composed recipes; see
[`ORBIT-UTILITIES-DIAGRAMS.md`](ORBIT-UTILITIES-DIAGRAMS.md).

## Run

From the repository root:

```sh
python3 -IBS pocket.py pilot counts
python3 -IBS pocket.py pilot describe table.group_rolling_summary
python3 -IBS pocket.py pilot plan - < examples/orbit-transform.json
# Review the plan, then pass its plan_sha256:
python3 -IBS pocket.py pilot run - --approve REVIEWED_SHA256 < examples/orbit-transform.json
```

The workflow executes only local calculations. The six operations require no
third-party package. Only the optional XLSX readback verifier uses
`openpyxl==3.1.5` (MIT), listed in
[`requirements-qa.txt`](../portable_transforms/requirements-qa.txt). Image
workers separately use optional Pillow 13.0.0 (MIT-CMU). Neither package was
installed for this handoff. Inputs are bounded to 1,000 rows, 40 columns and
finite numeric cells within 1e12. Nulls remain explicit; booleans remain distinct
from numbers; ordering never coerces unlike types. This is not arbitrary
precision accounting, person matching or expression evaluation. See
[`portable_transforms/README.md`](../portable_transforms/README.md) for each
worker's detailed semantics.

## Verification

The new workers passed 21 direct positive calls and 32 refusals, then the same
cases through unified MCP; see
[`transform-native.json`](receipts/transform-native.json) and
[`transform-unified.json`](receipts/transform-unified.json). The editable
workbook transport passed 8 positive calls, 8 refusals and an independent XLSX
readback in [`transform-transport.json`](receipts/transform-transport.json).
Pocket's six-step planner receipt is
[`orbit-transform.json`](receipts/orbit-transform.json); its suite checks
exact numeric results, replay, typed output-field matching, invalid recipe
bounds and fail-closed division. The full source-pack verification runs all
226 operations and negative controls without external calls; see
[`unified-226.json`](receipts/unified-226.json). Historical 213-operation
evidence remains available separately.
