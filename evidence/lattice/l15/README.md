# Lattice L15-B — independent flat-shape parity witness

A follow-up evidence package for the exact L01 flat scalar version report
and L15 nested typed-path audit. This is an independent synthetic
analytic acceptance check, not a new route and not an edit to either
owner's implementation.

Source baselines:
- Main observed `daefae5d82e2f06337748607a132e0c2f0482b16`;
  claim issue #1 comment 8244267986.
- L01 PR #72 head `98a97504ab44ea870cab105a3a30c11ebfcda5c0`,
  schema_drift.py SHA-256
  `ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9`.
- L15 PR #147 head `d9d8ee3497a0557a66dd2d64cbee443bfaa41e1f`,
  nested_shape.py SHA-256
  `04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d`.
- Exact reviewed combined L20 source ZIP SHA-256
  `795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f`.
  Both modules extracted independently from that archive and rehashed.

## Replay from extracted source ZIP root

Python 3.10+ standard library only; tested here on 3.12.16:

```sh
sha256sum -c evidence/lattice/l15/SHA256SUMS
python3 -B -m unittest -v evidence.lattice.l15.test_parity
python3 -B -m evidence.lattice.l15.parity_witness | cmp - evidence/lattice/l15/parity.expected.json
```

Witness CLI runs only the fixed synthetic suite; no generic runtime
dispatch or caller-supplied data. Each component invoked under a verified
source-file pin using fixed imports. All code/data local; no network,
install, account, provider, registry changes, or deployment.

## Independent oracle

For each case, a new oracle enumerates rows containing each literal field
and maps exact Python classes to scalar type labels. It computes
absent/null rate direction using standard-library Fraction arithmetic
rather than either module's cross-multiply function. Root counts,
empty-object observations, and nested node totals for flat records are
calculated directly from documents. The complete L01 and L15 actual
reports must match their independently constructed expected reports
byte-for-byte after canonical JSON encoding. A second check directly
projects L15 top-level typed key paths onto L01 fields and compares
counts and direction labels. An injected wrong output from either tool
must fail the witness.

The shared domain is arrays of bounded flat scalar JSON documents under
L15's explicit documents mode. Root and empty document behavior is checked
independently. Keys with dots, slash, numeric-looking and empty names,
Unicode composed/decomposed spelling, booleans versus integers/reals,
null vs absent, unequal denominators, and two empty or one empty
document collections are explicit fixed fixtures. Maximum shared row
and field shapes are included. A documented deterministic unsigned
32-bit LCG generates 256 further distinct bounded input cases.

Intentional semantic presentation differences are handled explicitly:
- L01 non-null type counts exclude null and store a separate null count.
  L15 includes null in its observed type map and type additions/removals.
  Full expected reports check both independently; direct parity filters
  only the L15 null type to match L01's non-null domain.
- L01 labels uncomparable_empty_snapshot, L15 labels
  uncomparable_empty_dataset; both are unavailable, not zero coverage.
- L15 root exists as its own path; L01 has no root entry. The oracle
  checks root separately rather than discarding the evidence.
- L01 required_observed and L15 empty-container/node fields are checked
  in each tool's complete expected report. No schema inference,
  declared contract validity, actual row pairing, or external source
  completeness is established.

Actual results: nine unittest methods passed, including both component
CLIs with independently expected output and deterministic witness CLI.
Eight fixed + 256 generated cases (264 distinct case receipts) proved
both full analytic comparisons and direct parity. These case counts
are not inflated into separate test-method counts. The deterministic
`parity.expected.json` contains exact canonical input and both actual
output hashes by case, plus aggregate receipt digest (canonical sorted
compact ASCII JSON without LF except whole file). No discrepancy found
within the tested shared flat domain. Test transcript and manifest
document exact source and receipt hashes. Broader nested structures,
non-shared limits, installed route invocation and real-world data
remain outside this witness.

New project-specific evidence and harness only; no external code or
license grant. Existing owner release/licensing decisions apply.
Next: shared integration lead independently read back exact receipt ZIP,
review witness and use it as supporting evidence for #147/#72, without
assuming either change is merged or live.
