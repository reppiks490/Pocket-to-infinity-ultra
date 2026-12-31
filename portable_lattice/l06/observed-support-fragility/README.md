# L06-V3-E: explicit observed-support fragility

Conditional mathematics on supplied bounded synthetic rows only. Input:
exact C availability_request with snapshot SHA and **empty uncertain_cells**;
caller exact canonical C receipt hash, explicit selected optional column
set, and <=6 distinct nominated **observed nonnull** cells (stratum_id,
zero-based row_index, column) in declared required/candidate vocabulary.
No actual source alteration, imputation, ranking, selection, recommendation,
probability or identity inference. Original missing/absent rows are not
converted to observations. Unselected optional field nominations may have
no effect. Nomination order canonical by stratum,row,column, mask bit1 means
hypothetically unavailable, opposite direction to L06-C/D gain bits.

Actual pinned C verifies no-change baseline and exact selected support
even if infeasible. For every mask, actual pinned A re-runs with selected
required+optional fields all projected to required, zero optional
candidates, original same row counts/strata thresholds, and only nominated
fields removed in a detached temporary copy. Empty selection with no
required fields retains one original optional candidate solely because A
requires a nonempty schema; required support remains empty conjunction.
No synthetic replacement values or persisted changed rows. Independent
direct geometry marks originally complete rows and counts unique affected
row ordinals; one cell addition to mask loses at most one row, two
nominated fields on the same row cannot double count. Every mask exact
A required support/count/threshold parity, original digest unchanged.
Each projected A canonical receipt digest emitted, raw values not emitted.

For each named stratum and all-strata simultaneous support, enumerate
all inclusion-minimal insufficient masks and inclusion-maximal sufficient
masks. One-bit removal/addition witnesses certify by monotonic nonincrease.
Baseline insufficient = empty minimal insufficient mask, loss_caused false;
no actual or hypothetical new insufficiency is attributed to a loss.
Otherwise conditional_breakable or unbreakable_with_nominations. Each
minimal insufficient witness contains failing named support/threshold/
shortfall and baseline deficit/row-incomplete count separately, newly
lost baseline-complete row ordinals and nomination bits only. No raw
values. All exact support vectors, bounds and counts of sufficient or
insufficient masks. No actual selection of features or exclusion advice.

Falsifier: two complete rows, threshold1, two observed bits on same row
never cause failure, two on separate rows require both. Equal baseline
and lower extrema with four nominations distributed 2+2 -> minimal masks
5,6,9,10; 3+1 ->9,10,12. Distinct cut structure despite same bounds.
Tests independent exhaustive subset/superset and direct row oracle,28
seeded tiny cases plus named stratum, baseline shortfall, no relevant
fields, cap6 (64 masks) and refusal, benign exact source tamper/cache.
Bound C baseline <=6 candidates,4 strata,128 rows; actual A projection
<=64 fixed scenarios, 512KiB raw input and 4MiB output. Strict JSON
duplicates/invalid types refused exit2/no stdout. Verified literal
same-buffer source pins before C activation, nested pinned loaders.
Trusted interpreter and entrypoint/controlled extraction required, not
sandboxing hostile concurrent filesystem or interpreter. No native proof.

From verified archive:
```sh
cd portable_lattice/l06/observed-support-fragility
python3 -B test_fragility.py
python3 -I -B observed_support_fragility.py < example.json | cmp - example.expected.json
```
