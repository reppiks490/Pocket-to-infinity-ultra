# Actual shared panel-delivery / survey-horizon alignment

Fixed synthetic acceptance only. The pinned V swap fixture is extended with a declared second wave; only the first of two roster entries is reported there. V still consumes the original selected wave and reports two delivered linked rows, one complete, on each side. R's explicitly projected survey-to-roster links come only from V's supplied analytic/flat/roster ordinal declarations. R executes two distinct reporting horizons; its first coverage request and all four parent survey stage receipts match V exactly on each side (ten comparisons). Collapsing the anonymous cubes to their four common survey dimensions gives identical counts. However only one linked roster history is jointly known/all observed; the explicit analytic swap moves the included-complete joint-known count from one to zero. This is not a change in delivery, cohort size, population rate or actual eligibility. A duplicate roster target refuses without output. The second wave's unreported entry is not imputed.

Run from a clean tree containing exactly the immutable source/fixture paths in SOURCE_PINS.json:

```sh
python -I -B evidence/lattice/l10/panel-delivery-horizon-alignment/verify_alignment.py
```

The driver validates every pinned byte and runs only fixed reviewed Python entrypoints in an isolated temporary tree with synthetic inputs. No raw rows or ordinal arrays are in the published result. Exact source tree identities in DIRECT_TREE_CHECKS.json; PREREGISTRATION.json records expected counts before execution. This is one new composite acceptance check and one negative control, not new product code, test-method count, canonical integration, installation or deployment. No identity inference, authentication or measured population inference.
