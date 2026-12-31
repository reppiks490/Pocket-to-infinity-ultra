# L06-V3-F: joint availability stress

Conditional offline symbolic complete-case diagnostics. Input exact
gain_request (L06-D with actual C gain receipt hash and one chosen subset),
loss_request (L06-E with actual independent no-gain C receipt hash and
same chosen subset), expected full canonical D and E receipt SHA-256.
Both requests must describe byte-equivalent canonical snapshot and same
selected optional columns. All exact D/E original nomination validation:
gain absent/null, loss observed nonnull, unique existing declared cells
on each side, disjoint sets, combined <=6 cells. No actual data change,
fabricated joint values, inference, selection, probability or recommendation.

Actual pinned D recomputes actual C and verifies exact gain-axis support
vectors from reviewed availability-only producer. Actual pinned E
recomputes actual no-gain C and A projected loss-axis support. Verify
both full receipts and same snapshot/selection/baseline. This tool
does NOT execute A on joint states or invent row values; joint results
are independently symbolic from original supplied availability only.
Earlier C gain producer internally used its fixed nonnull availability
marker and preserves original values; E uses detached omission copy as
documented. All five exact literal source dependency lengths/SHA preflight
before either same-buffer module activates, original nested checks preserved.

For each original row, determine fixed missing fields among required+
selected columns, missing nominated gain bits, and relevant observed
loss bits. Row complete iff no fixed missing field, all required gain
bits active, and no relevant loss bits active. Enumerate every independent
Cartesian gain/loss mask pair <=64. Gain/loss axis vectors exactly match
actual D/E; baseline exact. Verify monotonic coordinate and total gain
nondecrease and loss nonincrease (at most one row per cell).
For each stratum and scenario, interaction = joint support−gain-axis
support−loss-axis support+baseline. Independently count newly gain-complete
rows blocked by one or more active losses on same row; interaction exactly
negative blocked row count. Previously complete rows' losses additive,
fixed-incomplete rows cannot contribute, no duplicate loss counts. Exact
feasibility by stratum and all strata, feasible/infeasible scenario counts
and always/sometimes/never, all support ranges. Counts not probabilities.
No antichain choice, ranking or removal recommendation. Output aggregate
counts, snapshot and receipt digests, canonical nomination counts/digests
(no individual row ordinals or values). Canonical mask ordering same
lexical stratum,row,column as input D/E; one bit means gain/lose available
respectively. Distinct from separate C/D and E antichains, not a claim of
actual observed availability.

Falsifier fixed same baseline1, gain2, loss1 axis results. Gain a missing
field in row0, while nominating a loss in its already observed required
field -> joint1 and interaction−1. Instead nominate observed loss in
a separate fixed-incomplete row2 -> joint2 and interaction0. Equal
marginal axes do not identify mixed support. Independent set union and
difference row oracle, 14 seeded controls, zero nominations, null/false/
zero, named strata, irrelevant optional column, receipt/selection refusal,
64-mask cap and raw output check, benign source mismatch.
Inherited C/D/E bounds <=6 optional candidates,4 strata,128 rows,512KiB
strict raw/canonical wrapper and 4MiB output, strict JSON duplicates/
invalid types refused exit2 no stdout. Trusted interpreter/entrypoint/
controlled extraction, no sandbox against hostile host, no native route.

From verified extraction:
```sh
cd portable_lattice/l06/joint-availability-stress
python3 -B test_stress.py
python3 -I -B joint_availability_stress.py < example.json | cmp - example.expected.json
```
