# ECMAScript synthetic weighted-score coverage
Pure bounded ES module with BigInt rational arithmetic for up to 500 declared synthetic item IDs, explicit weights and supplied observed scores. Distinguish absent/missing/null/blank/invalid/valid zero, observed-only weighted score and exact full possible interval; no imputations or official grade. Same 1000-digit aggregate percentage refusal as corrected Python source; no approximation. Node test executes exact original worked object and boundary tests. Inputs are parsed plain JSON data (not arbitrary JS objects/getters or raw JSON parser). JavaScript cannot distinguish lexical integer 1 from 1.0 following parsing, so raw parser parity is not claimed. No actual browser, external service, student records or deployed Pocket.

`node --test test_score_coverage.mjs`

Python source files preserved only for later exact safe differential verification, not generic registry.
