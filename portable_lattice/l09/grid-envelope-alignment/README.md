# L09-V3-H · Explicit UTC-grid membership and declared interval envelope alignment

Earlier L09 A–G cover independent or finite coupled capacity envelopes and
local/paired overload geometry. L19 comparative presents coverage and
capacity separately. This fixed offline handoff links actual original
L03 UTC-second grid coverage to actual L09-A capacity uncertainty
envelope through an **explicit zero-based seconds coordinate contract**.
It intersects a caller-specified unique-grid-point reporting mask with
declared interval arithmetic, not inferred data coverage, measured
capacity/load, probability, allocation, scheduling, dispatch or optimization.

A single supplied timestamp on a grid point does **not** establish that
the bucket was fully observed or that a declared demand or capacity was
measured. The point only labels the corresponding expected half-open
bucket for this explicit mathematical reporting mask. Duplicate grid
points and missing grid points are separately classified; off-grid and
out-of-window occurrences do not label any bucket. Unknown declared
capacity coverage remains unknown even within the unique-point mask.
No observation values are inferred or used as demand/capacity.

From fresh ZIP extraction root (Python standard library):

    P=portable_lattice/l09/grid-envelope-alignment
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/grid_envelope_alignment.py" < "$P/example.json"
    python3 -I -B "$P/grid_envelope_alignment.py" < "$P/example.unknown.json"
    python3 -I -B "$P/grid_envelope_alignment.py" < "$P/example.nonoverload.json"
    python3 -I -B "$P/grid_envelope_alignment.py" < "$P/example.partial.json"
    python3 -I -B "$P/grid_envelope_alignment.py" < "$P/example.empty.json"
    python3 -B "$P/test_alignment.py"

Request exact {grid,envelope,mask}, mask literal "unique_on_grid_only".
grid = {request,receipt_sha256}; request exact L03 original input
{start,end,step_seconds,observations}, strict canonical UTC Gregorian
whole-second Z timestamps. envelope = {request,units,binding_sha256,
receipt_sha256}; request exact L09-A {window,intervals,schedule}, explicit
units exactly {duration:"seconds",demand:<nonblank literal UTF-8 label
≤128 bytes with control/format/line separator refusal>}. No implicit unit
conversion. binding_sha256 binds canonical {units,request}. Receipts
are SHA-256 of complete actual L03 or L09-A canonical reports, no final
newline. Canonical ASCII-escaped UTF-8 sorted-key compact JSON, no floats,
duplicate keys or negative zero. L09 window must be exactly [0,N],
N exact UTC second difference end-start, within signed32 endpoint cap.
Grid start corresponds to offset zero by this explicit contract; no
absolute POSIX floating timestamps or alignment inferred. Empty window
valid, final expected bucket clipped at exclusive end. Includes only
explicit supplied weighted demand and declared min/max capacity spans.

Three literal reviewed exact runtime files L09 A, original interval
ledger and L03 grid module verified by length/SHA before activating
exact checked A and grid bytes. A independently rechecks and compiles
its exact root. No caller-selected modules, code paths/cache,
unknown code or dispatch. Integrity pinning not hostile runtime
sandbox. Actual L03 and A recomputed and full receipt digests checked.
Independent Gregorian conversion and count/gap reconstruction reconciles
complete actual L03 observed/off-grid/outside point multiplicities,
expected/observed/missing buckets, duplicate excess and gap ranges.
Independent elementary partition of clipped demand boundaries, known
capacity span boundaries and expected bucket boundaries (not dense
second expansion), and direct active demand sums; every elementary
cell exactly agrees with corresponding actual A load, active/zero
counts, capacity and status. Sum all cells to actual A known/unknown,
overload durations, idle/empty/zero-weight durations, peak and demand
raw/inside/outside arithmetic, capacity/deficit/unused endpoint totals.
Every grid-class and status partition conserves full durations and
declared load; class endpoint sums match original A.

Report: exact grid/envelope/binding/input digests, explicit units,
window duration and bucket count unique-on-grid, duplicate-on-grid and
missing-on-grid (a duplicate bucket is not the excess observation
count). Cross partition: three grid classes by four actual envelope
statuses guaranteed_overload, possible_only_overload,
no_overload_possible, unknown. Per cell duration and declared demand
unit-time, detailed elementary offset/ordinal/status witnesses.
Per grid class known and unknown durations and respective declared
demand, exact min/max capacity/deficit/unused integrated endpoints on
known coverage only, null if no such known duration. The unique-point
mask repeats its corresponding grid class summary; it is a label
selection over caller-declared arithmetic, not measurement. Endpoint
balances follow A: known demand+unused_min=capacity_min+deficit_max,
known demand+unused_max=capacity_max+deficit_min. Marginal extrema
under A independent span bounds are not inferred jointly attainable;
unknown never zero-filled; known capacity zero retained. Integer
unit-time serialized as exact decimal strings, not floating ratios.
No output observation payload or inferred data/actual capacity.

Caps here: 128 expected buckets, 4096 supplied observations, 128 demand
intervals, 64 known schedule spans, 512 clipped elementary cells,
524288 combined wire and output bytes; original UTC grid and signed32
integer domain rules inherited. Strict malformed, stale, incompatible
units/window/receipt, over-cap or dependency mismatch refuses exit2
fixed sanitized stderr and no stdout. Valid empty/unknown results
return diagnostics exit0, no actual source failure implied.

Synthetic falsifier: same envelope load4 across five seconds with
known overload at offset0, known equality at1, possible overload at2,
unknown at3, equality at4. Same one unique point and one duplicate
bucket, same total unique counts and duplicate excess; moving unique
timestamp between offset0,3,1 changes unique-mask declared deficit
bounds [3,4]→null→[0,0], despite unchanged full envelope and grid
count margins. Other fixtures include partial terminal bucket,
off-grid/outside/duplicate, clipped demand and empty window. 10 new
actual methods, 20 seeded independent tiny dense-second oracle cases,
bound/cap/large integer, zero duration, zero capacity and zero weight,
stale/invalid unit/domain/receipt, wire and benign changed dependency.
No dense expansion production. No real data or host/registry/native,
merge/deployment or operation. Exact original dependency source copies
embedded ZIP only; no loose dependency files published or edited.

Claim #1 8269603954, #125 parent 428fc0ebdd2644e6b99fe4a03f204456722c10e5,
main 754a21b10828fc7c64cb1adfe1b3ad17058b467f, L03 pin
5d8671228e1fdd6f1a1a27adbb94b5a3b495db12.
