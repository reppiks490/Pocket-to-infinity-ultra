# L03-V4-B · Explicit range and supplied point reconciliation

Compare the exact uncertain UTC grid contract A with exact UTC second
observations explicitly supplied by the caller. A's forced points are
forced only among maximum-cardinality injective matchings; an actual
supplied point list can have less distinct occupancy, including missing a
forced-at-maximum point, without contradicting its declared ranges.
No uncertain range is converted to an observation, assignment chosen,
identity inferred, or external evidence fetched.

Input exact JSON {range_request,range_stdout_sha256,supplied_points,
point_stdout_sha256}. range_request is the original A envelope
{start,end,step_seconds,observations} with explicit observations
{id,earliest,end_exclusive}. supplied_points is exact complete unique
caller ID roster as {id,timestamp}, same literal IDs, no inferred
matching/order. Every supplied UTC second must satisfy its own declared
half-open [earliest,end_exclusive), including outside grid window if
range permits. Reject absent/extra/duplicate ID or contradictory range.
The root point request reuses exact grid metadata and projects the
explicit supplied timestamps in declared ID order; caller's expected
point digest binds the actual root CLI output. Both SHA-256 digest pins
are exact raw stdout including terminal LF, not interchange of A
compact vs root space-separated JSON serialization.

Actual verified direct A entry and original grid root executed on two
fixed literal CLI paths in a private staging tree from three exact
checked source buffers; no caller-selected path, arbitrary dispatch
or source import lookup. Original source files unchanged. Trusted
runtime/stdlib/host; pinning not hostile-runtime sandbox. Exact existing
A output verifies declared feasible edges and the independent
BFS-alternating matching (including omitted bucket maxima) for all points.
Recompute full root ledger independently via canonical timestamp parser,
exact integer second differences, gap range boundaries, point counts,
duplicate/on-grid/off-grid/out-window separation and conservation;
compare full actual root result. No output timestamps or IDs, no hidden
raw source echo. Mathematical matching maximum is upper bound for
supplied distinct aligned points; never compare duration or actual
measurement. Roster equality is caller assertion, not source identity.

Output exact aggregate counts: expected points, maximum distinct coverage,
supplied distinct grid points, nonnegative shortfall, duplicate aligned
observations, in-window off-grid observations and out-of-window observations;
3 A classes forced/optional/uncoverable each supplied-observed and
not-supplied-observed (uncoverable observed must be zero). Separate exact
fractions over expected points; zero denominator null. Counts preserve
explicitly zero vs unavailable scope. No external source completeness,
authenticity, operational / actual coverage guarantee or probability.

Synthetic falsifier: grid points 0,2 in [0,3), two ranges [0,3);
maximum2 and both forced at maximum. Caller exact points A=1 (off-grid),
B=0 (on-grid) produce observed1, shortfall1, one forced not supplied
observed. Alternate exact points A=0,B=2 attain maximum2. Same valid
ranges and same actual A receipt; exact root receipts differ.
Outside-range timestamp refuses; valid within-range but outside-window
is separately counted. Duplicate exact timestamps count distinct point
once; zero window produces no occupied points.

Bounds original A ≤64 ranges/64 expected points, canonical Gregorian
UTC seconds (no leap seconds), 1≤step≤366 days, ≤128 UTF8 bytes IDs,
A request≤262144 UTF8 bytes, wrapper wire≤524288 bytes inclusive,
root request/output≤1048576 bytes; two fixed 30s local CLI timeouts.
Strict duplicate/float/nonfinite/malformed input and source/receipt
drift refuse exit2/no stdout. No external providers/install/native/
registry/merge/deployment.

From clean extraction:
    P=portable_lattice/l03/range-point-reconciliation
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_reconciliation.py"
    python3 -I -B "$P/reconcile.py" < "$P/example.shortfall.json" | cmp - "$P/example.shortfall.expected.json"
    python3 -I -B "$P/reconcile.py" < "$P/example.attained.json" | cmp - "$P/example.attained.expected.json"

Ten new tests, 12 independent seeded exhaustive tiny matching
controls within one method, actual full 64×64 dense case, roster input
permutation, zero/empty, contradictory range/ID/digest and wire refusals,
benign dependency drift. Two new exact CLI fixtures. Original A and
verified-entry methods not recredited. No earlier candidate ownership,
registry or source activation beyond these fixed offline reviewed CLIs.
Origin #109 a03fbea1b2f889a3ff63b0e33e9683d5c0794ee6.
