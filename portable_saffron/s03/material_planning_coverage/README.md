# Material planning coverage
Original offline batch audit composed with exact material pack planning. Up to 500 caller-declared unique material IDs with same-unit requirement/pack size and one supplied stock observation each. No matching or unit conversion. Explicitly distinguishes absent stock row, missing quantity, null, blank, invalid, exact unit mismatch and planned. Use actual zero only when supplied. Invalid declarations/duplicate IDs/undeclared stock refused; nonfinite stock rejected. Completeness uses all declared IDs; known-pack count covers only planned items and is NOT a complete plan when others are unplanned. Quantities are not summed across distinct materials. Exact rational required, shortfall and surplus, whole pack counts. No prices, purchase, external access or orders.

`python3 -B material_batch.py < example.json`
`python3 -B test_material_batch.py -v`

Example 2 of 8 items planned; 33 known packs, six unplanned with different reasons. Synthetic or authorized non-sensitive input only.
