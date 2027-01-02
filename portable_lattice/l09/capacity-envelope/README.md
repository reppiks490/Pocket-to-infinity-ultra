# L09 V3-A: exact declared capacity uncertainty envelope

Fixed offline arithmetic over caller-supplied weighted half-open demand
intervals and nonoverlapping positive-length capacity spans. Capacity has
a declared lower and upper integer bound per span; no real measurement,
forecast, resource allocation, scheduling/dispatch, optimization or
external source. Unknown schedule coverage is excluded, not zero-filled.

From verified source archive root:

```sh
python -B -m portable_lattice.l09.capacity-envelope.envelope < portable_lattice/l09/capacity-envelope/example.json
python -B -m unittest -v portable_lattice.l09.capacity-envelope.test_envelope
```

Request has exactly `window:[start,end]`, `intervals:[{id,start,end,weight}]`
and `schedule:[{start,end,min_capacity,max_capacity}]`. Endpoints are
original L09 signed 32-bit integer bounds, half-open; empty window valid.
Demand IDs unique, validated by exact original L09 ledger. Weight and
capacity endpoints nonnegative integers up to 2^31−1. Demand may be
clipped or outside the window under the original exact ledger. Zero-width
demand and zero-weight active intervals are retained in accounting. Capacity
spans must be positive and fully inside the window, min<=max; touching
is allowed, overlaps, zero-length, inverted or outside schedule refused.
Input ordering does not alter output; all endpoints subdivide the sweep
and simultaneous demand endings/starts apply at the same boundary.

Assumption: within each supplied capacity span the unknown capacity belongs
to its inclusive [min,max] and all span choices are independent. For
constant weighted demand D on a sweep segment and [L,U], statuses are
guaranteed overload (D>U), possible-only overload (L<D<=U), no overload
possible (D<=L). Possible overload is the inclusive sum of guaranteed and
possible-only durations. Equality is not overload. For unknown schedule
coverage, segment capacity and deficit/unused quantities are null and
duration and demand-unit-time are separately counted. If no known duration,
aggregate capacity/deficit/unused bounds are null, not inferred zero.
Zero capacity over a known positive-duration span is distinct and exact.

For known segments of length t:
- capacity unit-time: [L*t,U*t]
- deficit unit-time: [max(0,D-U)*t, max(0,D-L)*t]
- unused capacity unit-time: [max(0,L-D)*t, max(0,U-D)*t]

Sum exact endpoints on known coverage. Each integrated endpoint is sharp
under the declared independent span bounds, by choosing every span's
lower or upper capacity. Deficit maximum and unused maximum correspond
to opposing endpoint assignments, not jointly attainable in general.
No claim all interior integer values are attainable or that any capacity
was observed. Output numbers of unit-time are base-10 integer strings
to preserve precision beyond safe JSON integers. Durations are caller
integer units; not automatically seconds, UTC timestamps, costs or
physical resource identities. Separate known/unknown demand and raw/
inside/outside clipping accounting; idle=empty+zero-weight-only.
Exact endpoint balances are enforced:
known demand + unused_min = capacity_min + deficit_max,
known demand + unused_max = capacity_max + deficit_min.
Coverage, status, raw/swept demand, bounds, and terminal zero conservation
must hold. Include canonical root unweighted ledger SHA, sorted request
SHA, exact sweep segment witnesses; no source completeness proof.

Bounds: 2,000 demand intervals and 2,000 capacity spans; 1 MiB raw and
canonical JSON input, 8 MiB serialized result; bounded signed endpoint
domain, integer-only strict JSON including duplicate key and negative
zero refusal. Malformed/overlimit input yields exit 2 sanitized stderr
JSON and no stdout; valid unknown or possible/guaranteed overload returns
a diagnostic report. No network, credentials, provider, arbitrary dispatch,
native registry or deployment.

The exact original L09 interval ledger bytes are reviewed and checked for
literal fixed sibling name, exact 6380 byte length and hard-coded SHA-256
before activation. The same SHA-verified bytes are compiled under a fixed
private module identity (no path lookup, cached bytecode, unknown caller
module or second source read). Missing, same-length modified, or appended
dependency refuses before activation, no benign marker executes. Exact
pinned root is reused to validate and account demand windows and cross-check
unweighted active counts. No prior source edits.

Tests include independent Fraction-based exhaustive assignment oracle on
120 seeded tiny multi-span cases, explicit touching and simultaneous events,
zero weights/known zero vs unknown, exact opposed endpoint bounds, fixed
point-bound reduction, extreme signed endpoints and exact large decimal
string integrated arithmetic, positive row/span/transport bounds, invalid
schedule/weights/duplicates, actual exact legacy root CLI projection,
actual dependency activation controls, output cap and exact fixture replay.
