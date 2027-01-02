# L10-C — cross-language eligibility bounds parity

Independent, pure ECMAScript ES module for the same exact synthetic
unknown-eligibility arithmetic as reviewed L10-B. No Node imports in
eligibility_bounds.mjs; separate cli.mjs supplies a fixed bounded Node
stdin/stdout adapter. Node v24.24.0 and Python 3.12 were exercised locally;
no browser, device, native app or production validation claim.

```sh
node portable_lattice/l10/js-bounds/cli.mjs < portable_lattice/l10/js-bounds/example.json
python3 -B -m unittest discover -s portable_lattice/l10/js-bounds -v
node portable_lattice/l10/js-bounds/cli.mjs < portable_lattice/l10/js-bounds/example.json | cmp - portable_lattice/l10/js-bounds/example.expected.json
```

One UTF-8 JSON request exactly `{"records":[...]}`, up to 1 MiB and 5,000
records. Strict duplicate-key-aware parser accepts the restricted original
L10 grammar (objects, arrays, strings, bool, null; no numeric JSON values).
UTF-8 decoding is fatal on invalid bytes. Required unique ID (128 UTF-8
bytes; Python-equivalent blank characters), eligibility fixed or unknown,
invited boolean, disposition none/partial/complete/excluded, optional
exclusion reason. Noninvited must have none; excluded needs a strict
lower snake-case reason; nonexcluded reason absent or null. Malformed/
bounds errors refuse fixed stderr JSON exit 2 and no stdout. No unknown
fields, raw IDs/record values echoed, eval, external dependencies or writes.
Pure module exports bounds(records), decodeRequest(text).

The numerator is either complete or complete+partial recorded response;
denominator is all eligible or invited eligible, four separate arithmetic
fractions. Known eligible/ineligible fixed; each unknown may independently
be eligible or ineligible, invitation/disposition fixed. With known count
N,D and unknown eligible-if-assigned successes S and failures F, lower
N/(D+F), upper (N+S)/(D+S), except when a preferred endpoint has zero
denominator: choose the other nonempty unknown class if available.
D=S=F=0 yields no valid positive-denominator assignment, not zero.
D=0 means an undefined assignment is possible. Each endpoint supplies
exact feasible unknown assignment count witness, including unknowns
outside the denominator (assigned ineligible in witness). Fractions
reduced using exact Euclidean gcd on bounded safe integers. No float division
except exact integer quotient after reduction, no probability estimate
or causal/population/representativeness inference, completeness or
named standardized survey rate.

The JS output is the exact *shared projection* of L10-B, not a reproduction
of its Python-specific schema label or complete L10 report SHA-256.
Tests compare every shared key/value/type via canonical sorted JSON
against the two pinned original Python components from L10-B remote
ZIP, then independently enumerate small unknown assignments to verify
endpoint fractions and witnesses. The byte-identical Python components
are bundled for parity replay only, not imported by JS.

Five tests: 122 valid paired actual Node/Python executions (1 fixture,
110 independently generated cases, 11 boundary cases including 5000
records, Unicode, prototype-like IDs, explicit null reason); 100 separate
brute-force oracle cases (four metrics each); 22 invalid inputs sent to
both CLIs. Exact fixture output and pinned source hashes in manifest.
Only synthetic evidence, no network, installs, browser/device execution,
population survey inference or deployment.
