# AQ11 V3-A · Traceable control and exception dossier
Fixed, offline synthetic inventory and model receipt reconciliation. It combines byte-exact reviewed AQ11 quantity-times-price and declared control total modules, with an optional validated AQ10 scenario model receipt. It does **not** edit accounting systems, infer corrections, declare truth, or authorize use of synthetic prices as real data.

```sh
python -B dossier.py < example.json
python -B test_dossier.py
```

Input is a JSON object with `baseline` and `scenarios` (empty allowed). Baseline contains:
* `inventory`: exact AQ11 quantity-identity request (rows, rounding, amount_scale, value_unit), each row with typed key, unit, quantity, unit_price, amount. Decimal values must be strings.
* `controls`: key, unit, total; unit is explicitly appended to each key before the pinned control-total reconciliation. Key length 1–7 permits the appended unit within its 8-field bound; bool/int/null/string remain distinct. No mixed-unit quantity sum.
* `round_at`: aggregate or per_row, the explicit controls policy; quantity-price identity always uses per-row rounding, and the independently rounded aggregate product and scope delta are shown. Since declared amounts already have the target scale, changing controls rounding scope does not alter those declared totals.
* `aq10_link`: null or an explicit object {receipt, scenario, key, unit, component}. The exact pinned AQ10 scenario.model recomputation must match all supplied receipt fields, selected scenario index and named component (variable_cost_cents or total_cost_cents). The group must have exactly one declared control identical to that component and inventory value_unit=cents, amount_scale=0. This proves only the synthetic model/declared control alignment, not cash, inventory, actual transactions or correctness of the supplied assumptions.

Output includes baseline hash, row hashes, exact AQ11 identity/total results and group contributions with declared, expected, aggregate and scope delta, source and control indices, mismatch witnesses and missing/duplicate controls. Balanced means both checks pass, not financial correctness; a zero net amount delta never erases offsetting row errors. Mixed units remain separate and review-required.

Scenarios (maximum 8) are independent copies of the original baseline, never sequential adjustments. Each {id, baseline_sha256, adjustments} explicitly binds to unchanged baseline SHA-256. Each {index, original_row_sha256, original_amount, new_amount} binds the exact original row and declared amount literal, replaces only that row's declared amount hypothetically, and refuses duplicate indices. Compute hashes as SHA256 of canonical JSON (ASCII escapes, sorted keys, compact separators). First run with empty scenarios to obtain baseline and row hashes. Hashes bind supplied values, not identity/authenticity. A valid but different new_amount is an explicit caller proposal, not a suggestion inferred by the tool. Only duplicate/invalid/tampered-original fields are refused; no attempt to authenticate caller intent.

Each hypothetical result contains rechecked identity and totals, separate status and input hash, unchanged baseline, per-group exact net amount change with old/new declared totals and mismatch indices, verified conservation, and applied=false. Control values, quantities and prices never change. A new amount must be within the intersection of both original validators: max 12 integral digits in declared amounts, max 6 fractional digits, quantized to amount_scale 0–6. Max 512 rows/controls, 8 scenarios, and one adjustment per row in a scenario; input max 262144 bytes, no duplicate keys/nonfinite values. Exit 0 for valid reconciliations even if review_required, 2 for invalid request, 3 for internal inconsistency.

Example: exact AQ10 variable model control 12 synthetic cents, two declared amounts 7 and 5 against expected 6+6; original group total passes with two offsetting anomalies. Hypothetical both to 6 is balanced with net change 0. Partial correction 7→6 alone yields total 11, control delta -1, remaining row anomaly. Example output preserved exact; no changes applied.

Pinned source dependencies included unchanged:
* #99 parent 1f60ff080e8b5f41d3ca15b52eddca382c2dec83: portable_alpha_quarry/v2/aq11/controls.py and quantity_identity/quantity_identity.py.
* #100 b52d89aa01f238ae0b17880cbcf8913e7dd81656: portable_alpha_quarry/v2/aq10/scenario.py (only reviewed model function invoked, not workbook writer).

Seven actual test methods / 47 fixed CLI invocations per green run, incl 28 separately seeded Decimal conservation oracles, signed inputs/rounding, typed keys, mixed units, zero quantity, original-row/digest tampering, AQ10 receipt tamper, 512/513 boundary. TDD baseline refusal against quantity-independent original controls CLI. CPython 3.12.16 Linux fixed entrypoints in memory because worker is read-only; no physical extraction or other-host claim.
