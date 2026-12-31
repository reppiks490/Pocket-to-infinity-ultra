# L10 V3-C — exact two-metric joint survey threshold support

L10-V3-B computes joint thresholds for **one** selected metric over
explicit caller-declared shared unknown eligibility across two waves.
This distinct count-only consumer tests two different metric constraint
groups in the **same** hypothetical assignment space. It never combines
populations, estimates actual eligibility, representativeness, population
rates, timing, probabilities or source completeness, or recommends an
assignment. Supplied synthetic records alone.

From checked extracted source ZIP root:

    python -I -B portable_lattice/l10/multi-metric-joint/multi_metric.py < portable_lattice/l10/multi-metric-joint/example.json
    python -I -B portable_lattice/l10/multi-metric-joint/test_multi.py -v

Input exactly coupled_request (original exact L10-V3-A two ordered waves,
explicit roster and shared_unknown_ids), metrics (exactly two ordered,
distinct original B metric names). Each metric object exactly metric,
constraints (1..8 original B target/op/value objects), receipt_sha256.
Metric names eligible_complete, invited_eligible_complete,
eligible_nonexcluded_recorded_response, invited_eligible_nonexcluded_recorded_response.
Targets before_rate, after_rate, change; operators <, <=, ==, >=, >;
exact signed integer/fraction string normalized by B (numerator abs <=1e9,
positive denominator <=1e9; no decimal/exponent/plus/whitespace/leading
zeros other than zero). Same constraint can repeat in a group, order kept.
No threshold coercion or selecting a metric from a name guessed at runtime.

Receipt digest grammar: lowercase 64 hex SHA256 of **actual original B
canonical stdout including its terminal LF** for exact object
{coupled_request,metric,constraints}. JSON sorted keys, compact comma/colon,
ensure_ascii=true, allow_nan=false, ASCII encode, add one LF; hash exact
bytes. No caller output numbers trusted. Actual B executed separately for
both exact supplied metric groups on same input, verify canonical stdout
bytes/digest, metric/schema and exact equal normalized A request digest,
reviewed A receipt digest and assignment count. A stale/rebound/swapped
receipt or no-terminal-LF digest refuses; digest equality is consistency
of supplied bytes, not authenticity or source truth.

Independent common-variable enumeration: known eligible contributions
fixed; each explicit shared unknown ID has one binary variable influencing
both corresponding wave rows, all other unknown occurrences separate
variables, same ID alone not coupled. For each of at most 4096 binary
assignments, use literal known metric definitions and raw supplied record
eligibility/invitation/disposition to compute both waves' exact
numerator/denominator pairs of both metrics. Aggregate exact 8-count
vectors (two metrics × before numerator/denominator, after numerator/
denominator) with multiplicity. Output each metric rate/change as reduced
rational string or null. Both denominators within a metric must be
positive for any of that group's original B constraints; otherwise
constraint/group satisfaction null. Conjunction status null if either
metric is undefined, never silently zero/false. Joint all-defined count,
satisfying count and all-defined nonsatisfying count, undefined union;
complete four-position denominator-positive pattern multiplicities
in explicit order metric1-before/after, metric2-before/after. Per-metric
own-defined counts, before/after/both-undefined, each constraint count,
group satisfaction count and group satisfying among joint-all-defined are
separate; compare each original B own-defined summary exactly, and
preserve B individual constraints and classification. Distinguish
each group individually possible in own-defined scope from each group
possible among all-defined but no joint solution. No respondent IDs,
variable selections, raw B witnesses or recommendation in output.

Falsifier (actual fixture): both waves fixed invited eligible complete
and none plus shared unknown invited partial. eligible_complete before
==1/2 holds only if unknown ineligible (otherwise 1/3);
eligible_nonexcluded_recorded_response after==2/3 holds only if unknown
eligible (otherwise 1/2). Two hypothetical coupled assignments both
defined; each metric group feasible once, conjunction impossible (0).
Uncoupled counterpart permits one conjunction. Metric-specific undefined
when invited-only denominator zero is not the same as both eligible
metrics undefined. An actual known uninvited eligible row permits one
defined metric while the invited-only metric is unavailable, so common
defined count zero despite a defined own metric satisfying its group.

11 actual new test methods: independent per-wave Cartesian+shared filter
and exact Fraction oracle for 20 deterministic metric/wave cases,
complete joint-count vector and pattern checks, exact 12 shared variables
4096 assignments and 8 constraints per metric, mixed/empty/own-defined
scope, stale/no-LF/swapped digest refusal, no respondent IDs echoed,
four same-length benign altered and missing dependency refusals before
activation, exact restore replay. Generated controls not extra methods.
No unknown activation, generic dispatch, external calls, installs,
trading, registry, native/browser/deploy. Source-only synthetic.

Bounds: original B 5000 roster per wave, exactly two waves, max12
independent binary variables, 1MiB original and wrapper raw/canonical JSON,
8 constraints each <=16 total, 4MiB serialized new result; each actual B
CLI stdout <=1MiB plus LF, 30-second actual pinned CLI deadline. Strict
UTF-8 JSON, duplicate keys, any numeric JSON tokens in outer metadata
refused (rationals text only); zero denominators explicitly null. All
original input validation applies; malformed or over-cap exit2 sanitized
stderr JSON, no partial stdout. Trusted interpreter/OS/stdlib required.

Four fixed reviewed dependency paths with exact sizes and SHA-256,
bounded reads size+1 of all before any dependency activation, stage
only checked same in-memory bytes in fresh private temp tree; literal
fixed -I -B B CLI argv reduced PATH/LC_ALL/TZ. Original B independently
binds reviewed A and sibling sources. No caller-selected executable path
or second unverified source read. Original dependency copies embedded
only within standalone ZIP, not loose replacements.
