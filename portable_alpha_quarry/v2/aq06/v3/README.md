# AQ06 V3-A · Exhaustive optimality certificate and capacity what-if

Offline, synthetic unit-demand assignment only. An independently computed certificate checks the original pinned capacitated dynamic program rather than merely trusting its answer. `certify` enumerates every indexed candidate tuple, derives the feasible/optimal counts and lexicographically first optimum, and refuses a mismatch with the pinned DP. `verify` recomputes the certificate independently of DP, including a canonical generalized Hall subset witness for infeasibility. It rejects extra/missing fields, changed problem bytes under canonical JSON, invalid witnesses, and changed tied selections. It is a reproducible bounded exhaustive proof, **not** a compact or zero-knowledge proof, signature, or scalable unrestricted optimizer.

```sh
python -B certificate.py < example.json
python -B test_certificate.py
```

Operations are exact typed JSON objects on stdin:

- `{"operation":"certify","problem":{"costs":[[0,1],[2,3]],"capacities":[1,1]}}`
- `{"operation":"verify","problem":<exact problem>,"certificate":<certify output>}` returns `{"valid":true}` only when all fields match the independent recomputation.
- `{"operation":"compare","problem":<problem>,"perturbations":[{"column":0,"new_capacity":2}]}` constructs each explicitly declared single-capacity scenario **independently from the original baseline**, returns complete certificate and signed cost delta (null if either status is infeasible), and does not change the original problem. Other costs and design remain unchanged. Resource numbers are zero-based and caller maps to synthetic lab slots.

Bounds: 1–12 rows, 1–8 columns, each capacity 0–12, total <=16, signed integer costs +/-1e9 or null forbidden, and Cartesian search count <=65,536; no boolean numeric aliases. 1–8 distinct (column,new_capacity) scenario pairs. Each scenario independently has total capacity <=16; cap applies per enumeration, not combined. 262,144 input bytes, duplicate JSON keys/nonfinite refused. CLI exit 0 on valid certificate or verified result; exit 2 invalid input/certificate; exit 3 internal solver inconsistency. `null` cost is not zero. Canonical SHA-256 binds exact typed problem, not author identity. No implied allocation action, schedule, cost forecasts, or licensed data.

Example: three synthetic experiment blocks, three resource categories (capacities [1,2,0]), baseline optimum 0; increasing zero-indexed category 0 to 2 improves cost by -5; reducing to 0 makes infeasible (Hall deficiency 1); increasing category 2 to 1 improves by -3. Each certificate contains full feasibility/optimum counts and selected columns. Exact JSON example output preserved.

Original dependency: byte-exact `capacitated.py` from #90 parent `0991abdd1fabf9e1dc30a2c2fa94e4be2df40e52`, path `portable_alpha_quarry/v2/aq06/capacitated/capacitated.py`. No modifications to V2 or AQ05. New fixed interface supports downstream AQ05 by sharing its indexed problem and translating columns through caller's declared mapping, not mutating its design.

Independent tests: 7 actual unittest methods, 62 CLI invocations per green run, including 36 seeded separately enumerated synthetic cases, exact 65,536 tuple boundary (2,520 feasible/canonical ties), signed costs, strict JSON, tampered certificate, zero/nonzero capacity and feasibility transitions. TDD baseline signed-tie request failed against unchanged prior CLI; new CLI passes. Tested CPython 3.12.16 on Linux via fixed in-memory code because attached worker filesystem is read-only; physical extraction/other hosts not claimed. For normal portable checkout tests invoke the file itself.
