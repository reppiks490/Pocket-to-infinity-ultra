# L09-V3-E — contiguous known-overload run geometry under global coupling

Fixed offline synthetic consumer of existing D local coupled exposure
and C global finite coupled-capacity receipts. C reports which integrated
global metrics coexist; D gives each known span's exposure and positive
overload event co-occurrence, not contiguous temporal runs. E computes
exact maximal contiguous known-overload runs in each supplied finite
feasible scenario and their joint integrated-metric counting distribution.
No actual outage, recovery, overload onset, measured capacity, probability,
allocation, selection, optimization, dispatch, recommendation or live data.

Request exactly local_request (original D wrapper with C request and
C receipt digest, ≤8 nominated known schedule ordinals), local_receipt_sha256
(canonical actual D report SHA256, compact sorted ASCII-escaped JSON
without LF). Actual pinned D recomputes C and checks supplied C digest,
all C fixed feasible A replays and independently validates local exposure.
E additionally actual C recomputes complete joint total tuples and
checks both caller pins. Independently enumerate original explicit
allowed capacity choices with exact equality and duration-weighted
integer budget conjunction. No inferred or arbitrary choices, no use of
D or C enumeration helper. Exact direct elementary boundaries clipped
demand and capacity endpoints, no expansion over huge durations; validate
known/unknown demand and duration. Per feasible scenario, each known
cell overload iff supplied weighted demand > its scenario capacity.
Touching consecutive overloaded cells merge even across touching capacity
span boundary. Known equality or nonoverload and unknown coverage
break the run; unknown is never scored as zero or presumed recovery.
Each run maximal contiguous known overloaded cells, start and exclusive
end in caller integer units, duration, left/right barrier: window,
known_nonoverload or unknown. A window-bound or unknown-bound run is
censored by supplied domain; "first_known_onset" is just start coordinate
of first known-domain overloaded run, not actual onset. Likewise
last_known_end is exclusive end of last known run, not actual recovery.

Per scenario exact C four metrics independently from cells, enforce
local known demand+unused=capacity+deficit and run duration sum equals
global known overload duration. Complete C global tuple count parity.
All D per-span exposure duration guaranteed/possible-only/never/possible,
exact local metric bounds, positive/zero-duration event counts,
nominated local/global joint counts and nominated pair event count
matrices independently reconciled with direct finite enumeration. No
silent scenario omission or repeated upstream tests credited as new.

Output run_patterns groups exact entire run geometry and global metric
tuple, counts distinct declared combinations; no capacity vectors or
selected scenario. Joint_run_metrics coalesces those counts by run
count, longest contiguous run duration, first known onset, last known
end and four global integrated metrics. Run count/longest bounds exact
attainable in supplied finite model; null for infeasible or unknown-only
domain. Known positive duration but no overload: 0 runs, longest0,
null onset/end. Infeasible valid request: empty patterns and joint table,
null bounds. No known capacity coverage: no runs, null run count/longest/
onset/end, null global capacity/deficit/unused/overload. Unknown duration
and demand separately reported; no run inferred across unknown gaps.
All scalar duration/run geometry exact caller integer units, integrated
global metric values exact decimal strings. Counts are not probabilities
or actual scenario occurrence rates. No raw capacity selections emitted.

Falsifier: four touching unit spans, each weighted load1, allowed
capacity0 or2, total budget4; exactly six feasible combinations, all
have C same global overload duration2, deficit2, unused2, capacity4.
Three adjacent low-span pairs yield one run length2; three separated
pairs yield two runs and longest1. Integrated overload identical yet
contiguity differs. First onset/last end and barrier distinctions retained.
Explicit unknown gap fixture splits two runs, known-nonoverload and
equality boundary controls do not confuse touch and separation.
No measured or probable persistence asserted.

Caps inherited C/D/A: 128 demand intervals, 64 positive known schedule
spans, ≤6 uncertain spans, ≤64 candidate combinations, ≤8 rules and
nominations, original signed 32-bit endpoints and nonnegative weight/
capacity exact integer bounds. Raw wrapper ≤524288 bytes, output ≤2MiB
inclusive LF, strict UTF8 duplicate-key refusal, integer metadata only,
all original C/A/D caps. Invalid stale digest/domain/shape or cap refuses
exit2 fixed stderr, no partial output; no truncation. Exact elementary
cells ≤385 under original cuts, no unit-second expansion.

Exact #125 parent e9ac11e00639b4c04c88a4da0512a7db0df7d168 original D
source ZIP SHA e71c53f978f040016613d7851c40197cbec41ab4120391fcbe5de9bbfc40778c,
remote blob551ae04eff1cde613e51be90387264878277436a (verified immutable
remote extraction). D local_exposure.py blob287bdbc20a79b92b8c9f1134f632dde135487bb4
9940B SHA e7231011c5fb36b9382b19389ea242c362708c8d10f88c1879a6e1171ee0528a;
C 10914B SHA20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713;
A 9560B SHA787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89;
root 6380B SHA8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309.
Check all four literal exact size/hash before any project source activation,
compile same verified D buffer; D/C/A independently recheck and compile
their pinned fixed dependency buffers, no arbitrary path selection or
package cache. Trusted interpreter/stdlib/entrypoint/OS required;
not sandboxing. Unchanged dependencies embedded ZIP only.

Eight actual methods, 30 independent tiny integer unit oracle cases for
complete run geometry and joint run metric counts (including infeasible),
actual 64 scenario boundary, raw512KiB/+1, signed32 extreme duration and
unit-time >2^53, no known/run/infeasible, touching/unknown/known-nonoverload
barriers and equality coupling, stale digest and four benign changed
dependency marker refusals. Representative red before CLI existed
(path strings sanitized only); exact fixture replays from fresh ZIP:

    sha256sum -c SHA256SUMS
    python3 -I -B portable_lattice/l09/coupled-overload-runs/overload_runs.py < portable_lattice/l09/coupled-overload-runs/example.json | cmp - portable_lattice/l09/coupled-overload-runs/example.expected.json
    (cd portable_lattice/l09/coupled-overload-runs && python3 -B -m unittest -v test_runs.py)

Claim #1 8255997918; observed main 0bcc074ff0f2324b7a62b0a78949816978a2679d.
No full-project suite, registry/native, main/host integration, deployment.
