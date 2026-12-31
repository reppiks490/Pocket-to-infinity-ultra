# L09-B · Weighted half-open demand/capacity interval audit

Original fixed offline audit of supplied integer intervals with explicit constant capacity and nonnegative integer demand weights. No scheduling optimization, resource allocation or dispatch, actual capacity measurement, data acquisition, or duration-weighted means. Source scope remains declared values only.

From standalone source ZIP root (Python 3.10+ standard library):

```sh
python3 -B -m portable_lattice.l09.capacity.capacity_audit < portable_lattice/l09/capacity/example.json
python3 -B -m unittest -v portable_lattice.l09.capacity.test_capacity_audit
```

API `capacity_audit.audit(window,intervals,capacity)`; strict exact JSON envelope. Window is [start,end] inclusive start, exclusive end, integer signed 32-bit endpoints, end≥start; each weighted interval exactly id/start/end/weight, distinct nonblank ID according to original L09. Capacity and weights exact nonnegative integers 0..2^31−1, no bool/float, all L09 input bounds (≤2,000 intervals, ≤1 MiB UTF-8 CLI input) apply. Max serialized result 16 MiB. Duplicate object keys, malformed IDs/shapes, wrong scalar types, nonfinite/oversize numbers, inverted intervals and duplicate IDs refused. Fixed sanitized JSON stderr, exit 2 and no partial stdout. Valid report exit0 even if overloaded.

L09 validates original interval declarations, clips to window, classifies fully inside/clipped/outside/zero length and provides unweighted ledger. Independent weighted sweep adds all clipped weight/count/zero-weight deltas at endpoints and checks each segment against L09 boundary and active count. Touching endpoints are not concurrent. Capped witness IDs are never used to compute weighted load. Every segment returns exact load, active count, zero-weight active count, over/at/under capacity status, idle flag, excess demand units and spare capacity units, demand/overload/unused capacity unit-time. Segment boundaries preserve unweighted interval changes even if load stays constant.

Over/at/under duration is exhaustive and disjoint over the half-open window. Idle duration is separate and orthogonal: zero demand load, whether no active intervals or only zero-weight intervals; with zero capacity, idle spans are also at capacity. Empty and zero-weight-only partition idle; zero-weight intervals still participate in the unweighted ledger. Peak load numeric; capacity and individual weights numeric ≤2^31−1, sum load ≤2,000×bound remains exact for interoperable binary64 JSON integers. Unit-time products may exceed safe binary64 integer range; all emitted weighted unit-time quantities are exact canonical nonnegative base-10 integer **strings**, including per-interval raw, inside, outside accounting, per-segment values and aggregate totals. Unweighted L09 values retained unchanged.

Conservation checks: over + at + under = duration; idle = empty + zero-weight-only; raw demand unit-time = inside + outside; weighted segment demand sum = clipped weighted input; inside demand + unused capacity = capacity unit-time + overload; weighted and unweighted segment boundary agreement. No optimization, fulfillment allocation, actual demand or capacity claim. Request hash over canonical compact ASCII sorted-key JSON of window,capacity, intervals sorted by literal ID; original raw CLI request hash separate.

Fixture window [0,8), capacity=3: load2 for first2, load5 for next2, load3 for next2, zero-weight and empty last2. Over2/at2/under4, idle2 (one zero-weight-only, one empty), demand raw24/inside20/outside4, capacity unit-time24, overload4, unused8. Independent 100-case integer brute oracle verifies demand and duration classifications; test includes 20-way overlap beyond capped witnesses, max 2,000 overlapping records, zero-capacity, empty window, full 32-bit signed endpoint span, and very large unit-time values.

Original L09 ZIP SHA 1a49f16ee44e2aca5912526292560c82b203e1bfe5e1e2a4d91d156b58484f69, exact source pin 8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309 (unchanged vendored solely for standalone replay). Main b5a2ec877391b710e84a3487b6f91e3673b2d107, #125 parent ac238a100b7ec3b209de1540a41f4d2ce7e96a46, claim 8244725070.
