# L06-J: explicit unknown-outcome paired sensitivity

Ordinary supplied synthetic data; actual L06-I observed paired discordance
and a separate caller-declared finite hypothetical sensitivity interval.
Not missingness imputation, data repair, population inference, causal
effect, likelihood, actual observation, or recommendation. Distinct from
I's observed-only complete paired table and fixed reference, H marginal
denominators, L06 availability/cost frontier or L12 panel status
completion. Some unresolved outcomes might be hypothetical Booleans only
under this explicit caller scenario; missing is not automatically unknown.

Exact input {discordance_request,discordance_stdout_sha256,
unresolved_cells,mode}. Mode exactly
explicit_unknown_boolean_context_sensitivity. discordance_request is
unchanged actual I request (H/A/root nested receipts), caller exact
lowercase SHA256 of actual I canonical compact sorted ASCII JSON stdout
including LF. All four literal reviewed source buffers exact length/SHA
before any activation, same checked bytes staged private, fixed I CLI
-I -B reduced environment, 90s outer deadline with I nested limits.
Trusted interpreter/stdlib/OS not hostile sandbox. No arbitrary
dispatch, providers, network, credentials, install, spend, registry/
native/deploy, original source edits.

Both named Boolean outcome columns are removed from the union of the
two actual H nominated complete-field sets; these remaining literal
columns are **fixed context fields**. Only supplied rows where every
non-outcome context field is observed non-null enter the scenario.
No inferred eligibility or source sampling. Context-excluded rows counted
and never hypothetically completed. Observed false, zero or empty text
in a non-outcome field counts observed; actual I validates all scalar
data and refuses non-Boolean observed nominated outcomes even elsewhere.

Caller unresolved_cells exactly declares every absent/null left/right
outcome in context-complete rows, by {stratum_id,row_ordinal,side,kind}.
Ordinal zero-based within that literal supplied stratum list, sides left/
right, kind absent/null distinct. Require exact set identity, no repeats,
unknown IDs/ordinals, missing or extra declarations, wrong missing kind,
or declared observed outcomes. No per-row/ordinal/IDs emitted. This is
an explicit scenario only, not a promise missing values are unknowable
or Boolean. No actual imputation or selected assignment.

Reconcile actual I exact per-stratum and pooled observed common 2x2
table, complete membership and outcome-state counts using independent
raw supplied rows. Keep I observed fixed-reference summary separately
unchanged. For each context-complete row, known Boolean side is fixed;
each explicitly nominated unresolved side hypothetically permits False
or True. Integer joint support convolution of per-row possibilities
computes (discordant count, signed FT−TF count) multiplicity. TT/FF
contribute (0,0), TF=(1,−1), FT=(1,+1). For fixed context-complete
denominator report exact joint support, reduced Fraction discordance
and signed right-minus-left rate, minima/maxima; do not assume
marginal extrema jointly feasible. Per-stratum local completion counts;
pooled support exact convolution across strata (product of local
completions). Completion counts are **not probabilities** or likelihood.
No full assignment vector stored/output. No hypothetical stratified
standardization; only the actual I observed fixed reference is retained.
At denominator zero one empty completion and null rates/rate bounds,
not zero rates; refusal is separate.

Falsifier observed TT pair + unknown left/fixed right true or false:
same observed common discordance0, yet signed hypothetical support
{0,+1/2} vs {−1/2,0}. For one missing left and known true right, only
(0,0) and (1,+1) attainable; marginal rectangular support misleading.
Both absent/null on a second row yield four possible combinations,
context-excluded non-outcome missing fields never completed.

Inherited max256 total rows, 4 strata, 8 candidates; <=12 explicit
unresolved cells, at most4096 finite Boolean completions. Outer raw and
canonical <=512KiB+8192; I request <=512KiB, output <=1MiB; strict
UTF8/duplicate keys, finite numeric tokens and original I domains,
bad receipt/declaration/dependency or caps fail closed exit2 static
stderr/no stdout. Eight methods, ten seeded independent Cartesian brute
oracles, actual4096 boundary, cap/refusal, four changed/missing source
gates and observed versus hypothetical distinction; initial actual
assertion failed because implementation absent, eight methods green.
Four exact CLI fixtures; no repeated upstream method credit.

From checked source extraction:
    P=portable_lattice/l06/paired-unknown-sensitivity
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_sensitivity.py"
    for n in example-positive example-negative example-null example-empty; do
      python3 -I -B "$P/sensitivity.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Local source-only review, origin #124356230fac1a49b41be518d2687838176f6d9d1c5;
main4b675a95af455ea347fd87db9b169e8325baa289. No publication in this phase.
