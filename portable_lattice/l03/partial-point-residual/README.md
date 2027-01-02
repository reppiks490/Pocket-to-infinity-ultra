# L03-V4-C · Partial supplied-point residual coverage ceiling

Version B reconciles a **complete** caller roster of exact timestamps
against declared timing ranges; it refuses absent, invalid or unknown
supplied timestamps. This fixed companion handles explicitly unresolved
timestamp records without treating missing information as a real
observation. It preserves actual B for the known-only projection and
full A for all declared ranges, deriving a conditional mathematical
upper bound for additional distinct grid points: unresolved observations
only, with all supplied timestamps fixed. No inferred assignments,
recovered observations, source truth, physical lower bound, coverage
confidence, likelihood, actual source timestamps, operational allocation
or recommendation.

## Practical offline use

A three-second declared window [2027-01-01T00:00:00Z,00:00:03Z), step=2
has grid points 00 and 02. Two explicit records: ID0 can lie in [00,03),
ID1 in [02,03). At intake, ID0 has a caller supplied held timestamp;
ID1's timestamp is **explicitly unresolved**, so roster_points is
[{"id":"0","timestamp":"2027-01-01T00:00:00Z"},{"id":"1","timestamp":null}].
The complete full A request declares both ranges; the known-only B
subrequest declares only ID0 and its exact supplied timestamp. The
actual full A and known B raw stdout SHA pins bind the exact inputs.
Complete working examples (including producer pins) are
example.held_on_grid.json and example.held_off_grid.json.
A consumer can inspect the residual ceiling before any missing
timestamp is supplied, but never populate an absent timestamp from it.
No unreported record is inferred.

Same full A unconditional maximum2. Held ID0 at 00 yields actual supplied
distinct1 + maximum additional1 => conditional ceiling2. Held ID0 at 01
is in-window off-grid but valid within own range; it cannot be moved or
treated unresolved. Supplied distinct0 + maximum additional1 => ceiling1.
Held ID0 at 02 covers the only point feasible for ID1, so additional0,
ceiling1. Off-window but inside own declared range similarly stays fixed
and separately counted. Outside its own range, invalid date or malformed
timestamp is refusal, NEVER downgraded to unknown. Duplicate known
timestamps preserve excess count and occupy a point only once.

## Contract

Input exact JSON {range_request,range_stdout_sha256,roster_points,
known_reconciliation_request,known_reconciliation_stdout_sha256}.
range_request exact original A grid/range envelope. roster_points one
{id,timestamp} for every declared literal ID exactly once; timestamp is
canonical UTC second string or JSON null only. Null is unresolved, not
evidence of absence, failure, actual timestamp or another range.
Literal IDs are caller identity only, no inference. Array order of the
full roster may differ; projection uses A declared order. Known-only
B must contain exact unchanged full grid metadata, exact known-only
declared range objects and exact supplied timestamps in full-declaration
order; empty subset valid. B's own original A and point receipt pins
unchanged; every non-null record validated inside own half-open range.
Both top-level digest pins SHA256 of actual producer raw stdout including
final LF. A full and B known-only actual literal CLIs from 4 exact
reviewed same-byte source buffers verified length/SHA staged privately,
no caller path/selection/dispatch, fixed interpreter trusted, not OS sandbox.

Reconstruct exact UTC integer-second grid and full range edges; compare
actual A edges/roster/maximum. Exact known point classification and
duplicate/off-grid/out-window conservation match actual B. Exclude all
already occupied aligned points from unresolved range graph; no known
observation can move. Independent iterative augmenting BFS computes
matching cardinality and verifies matching plus same-size bipartite
vertex-cover certificate for full, residual, and each absent point's
excluded optimum. No chosen timestamp/assignment or point identities
emitted. Non-isolated residual point is attainable among some maximum
matchings (if unmatched, swap its matched neighbor); forced iff excluded
optimum decreases, optional otherwise, isolated uncoverable by unresolved.
These are residual-maximum classification counts of currently unlabelled
expected points, not inferred observations. Conditional ceiling =
known supplied distinct + maximum additional distinct ≤ unconditional A
maximum. All-known degenerates to exact B supplied distinct count;
all-unresolved degenerates to full A maximum. Unknowns need not all be
assigned distinctly; full assignment feasibility not established.
No implication that supplied timestamp list is complete physical truth.

Output anonymous aggregate counts, known and unresolved roster count,
known duplicate/off-grid/out-window, expected points, known distinct
supplied/missing expected points, unconditional maximum, maximum additional,
conditional ceiling/shortfall and residual missing-at-maximum, residual
forced/optional/uncoverable count partition, exact fractions over expected
points (zero denominator null), input/source receipt digests. No raw IDs,
timestamps or selected allocations. Source-only synthetic/public-safe
contract.

Bounds original A/B ≤64 roster and points, canonical Gregorian UTC
seconds, positive step≤366 days, ID ≤128 UTF8 bytes, nested A request≤262144
and B≤524288 UTF8 bytes, own wire≤1048576 including LF, output≤262144.
Strict duplicate/float/nonfinite/malformed/source pin/receipt mismatch
or invalid known subset refuse exit2, sanitized stderr/no stdout.
Two fixed local CLI timeouts 60s, actual nested producer limits retained.
Valid mathematical zero/empty returns exact output. No network/install,
registry/native/merge/deploy or actual data recovery.

From clean extraction:
    P=portable_lattice/l03/partial-point-residual
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_residual.py"
    python3 -I -B "$P/residual.py" < "$P/example.held_on_grid.json" | cmp - "$P/example.held_on_grid.expected.json"
    python3 -I -B "$P/residual.py" < "$P/example.held_off_grid.json" | cmp - "$P/example.held_off_grid.expected.json"

Ten new actual methods, 8 independent tiny exhaustive matching controls
within one method; actual full64×64 bound with 32 fixed duplicates and 32
unknown yields conditional ceiling33; explicit known-only mismatch and
roster order, all-known/all-unresolved, zero window, out-window/duplicates,
Hall contention, stale/invalid/overlimit and benign changed-source refusal.
Two exact fixed CLI fixtures. No earlier A/B methods recredited.
Origin #109 d077160ca92814f9567a0f2e0c5ca21f676deab7, immutable prior
dependencies embedded ZIP only, no loose overwrite.
