# L02-V3-H · Exact joint directional multiset edit budgets

Earlier A/B verify concrete hypothetical endpoint deltas and inverse
replay; C–F evaluate count constraints and caller nominations, and G
compares literal aggregate invariance. None evaluates simultaneous
directional whole-row edit costs relative to all three original snapshots
across every feasible alternative. This diagnostic counts exactly which
edit-cost tuples occur under the original constraints and optional caller
nominations and whether explicit baseline budgets are jointly attainable.
No chosen alternative, recommendation, action, repair or actual merge.

From clean source ZIP extraction root (Python standard library):

    P=portable_lattice/l02/edit-budget
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/edit_budget.py" < "$P/example.json"
    python3 -I -B "$P/edit_budget.py" < "$P/example.conditioned.json"
    python3 -I -B "$P/edit_budget.py" < "$P/example.nominated-obstruction.json"
    python3 -I -B "$P/edit_budget.py" < "$P/example.globally-infeasible.json"
    python3 -B "$P/test_edit_budget.py"

Request exactly F input (base,left,right,key_fields,snapshot_sha256,
receipt_sha256,constraints,feasibility_sha256,cores_sha256,
influence_sha256,nominations) plus obstruction_sha256 (exact canonical
actual F complete report digest, no final newline) and budgets array
of 1–3 unique caller-explicit baseline objects, exactly:
{side:"base"|"left"|"right",max_removed,max_added,max_total}. Bounds are
nonnegative integers, removed/added each ≤300, total ≤600. Each budget
requires all three caps together; a missing cap is invalid, not assumed.
Canonical JSON UTF-8 sorted keys, compact separators, finite scalars,
no Unicode normalization. Original row count/presence/type constraints
and caller nomination semantics untouched. Whole typed-key groups,
multiplicity, absent/null and signed zero retained; no individual record
matching or field edit inference.

Eight literal exact reviewed dependency files (F/E/D/C/B/A/original
multiset/replay) checked length/SHA before activating exact checked F
bytes. F/E/D/C/B nested loaders independently check their fixed source
closures before compile. No caller-selected imports, paths, cached
bytecode or arbitrary dispatch. This is integrity pinning, not sandbox.
Actual F recomputes earlier receipts and constraints/nominations.
Independently reconstruct complete original typed groups using canonical
row-token Counters, verify all A group status/count/hash and nonconflict
selected groups, enumerate at most 81 hypothetical whole-group combinations
and directly apply original constraints. For each qualifying combination,
compute exact multiset differences vs each original snapshot (removed,
added and matched) and verify original_len=matched+removed and
candidate_len=matched+added. Actual reviewed original L02.compare is
invoked for **each of three origins per globally feasible combination**
and must agree exactly with independent counts. Its raw residuals are
not emitted. Repeated producer computations are dependencies/parity
calls, not new test or function counts.

Output: digest-bound global and all-nomination feasible reports; each
exact joint six-dimensional cost tuple distribution in fixed order
(base removed, base added, left removed, left added, right removed,
right added). Tuple multiplicity counts hypothetical side combinations,
not distinct datasets, probability, weight, real operational cost,
record edits or statistics. Per-component min/max bounds may not
co-occur. Individual budget counts follow supplied budget ordinal order,
requiring all caps within that budget. Joint budget count requires every
budget simultaneously. Empty original/nomination feasible set gives
empty distribution, null bounds, zero counts; valid budget infeasibility
retains nonempty original/nominated evidence. Classification distinguishes
globally_infeasible, nominated_obstruction, budget_obstruction and
budget_feasible. Underlying F classification separately retained.
No chosen full combination, raw row/key, repair or budget recommendation.
Actual F/C may internally verify a hypothetical constructive B witness;
the new diagnostic uses none as a chosen resolution.

Costs count exact whole row insertion/removal occurrences, not inferred
pairings. Baseline multiplicity preserved, changed row with same key
contributes removal/addition rather than assumed one-field edit.
Fixed nonconflict selections contribute costs too. Exact parity calls
count exactly 3×globally feasible combinations. Reports and digests may
disclose information; synthetic/public-safe inputs only.

Caps inherited: 4 conflict groups, 81 combinations, ≤8 original
constraints, ≤4 nominations, 300 supplied rows, ≤262144 canonical
row bytes, 524288 raw wire bytes, 262144 output bytes. Invalid/stale/
malformed/over-cap input, mismatch or dependency tamper refuse entire
report (exit2 sanitized stderr, empty stdout). Valid mathematical
impossibility exit0; no operation implied.

Falsifier: two different typed keys integer 1 and boolean true; base rows
both contain A, left both B, right both C. Every one of 9 combinations
has row_count=2, string-kind occurrence count=2. Every side separately
admits 5 choices under max_removed=1,max_added=1,max_total=2. Any pair of
budgets admits precisely two combinations. No three budgets jointly fit
because only two whole-group slots can preserve three distinct baseline
choices. Fixture has no chosen resolution. Conditional case restricts
one caller nomination and budget; separate nomination obstruction and
global impossibility distinguish empty feasible sets. Tests independently
use original typed tuples/float.hex and Counter difference, 16 seeded
cases, pair budgets, duplicates/directional counts, signed zero, null/
absence, fixed groups, 81 cap, stale/malformed/wire and dependency
guards. Historical test-only A CLI uses fixed clean extraction path for
ordinary imports; production fixed loader uses same checked bytes.
No native/registry/host, real data, actual merge or deployment.
Dependencies embedded ZIP only, no loose originals edited.

Claim #1 8257296400, #85 parent 04c800f3286ed20d49ad642cfb9257f6e71a0a55,
observed main 4621cbe6a8ea23f735aaae3d8e8162be40285c66.
