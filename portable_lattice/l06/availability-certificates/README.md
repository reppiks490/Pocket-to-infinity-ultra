# L06-V3-D: conditional availability certificates

Offline synthetic research diagnostic, building on exact reviewed L06-V3-C.
Input: one valid C availability_request, caller's canonical C receipt SHA-256,
and a caller-selected set of optional column names (not a recommendation).
Recompute actual C and reject receipt mismatch. Independent direct row
presence/nonnull support counts for every nominated availability mask, with
C selected subset support bounds, baseline, feasibility count and witness
crosschecks. C validates nomination and work limits (6 unavailable cells,
6 candidates, 4 strata, 128 rows; 262144 support-work units); input 512KiB
and output 4MiB. No arbitrary dispatch or external activity.

Mask bit ordering = C canonical sorted nominations (stratum, row index,
column). A bit means that nominated absent/null field is hypothetically
available, not an observed or fabricated value. Non-nominated absent/null
remain unavailable. Support vectors follow sorted strata, labels in strata.
Every immediate mask addition is checked coordinatewise monotone. For a
named stratum or simultaneous all-strata condition, every inclusion-minimal
sufficient mask has all its one-bit removals insufficient; every
inclusion-maximal insufficient mask has all its one-bit additions sufficient.
By monotonicity those neighbor certificates are equivalent to the entire
subset/superset condition. Counts cover all explicit Cartesian completions;
not probabilities. Obstructions at maximal insufficient masks specify
failing named stratum, exact threshold/support/shortfall, incomplete rows
and missing relevant field names, including fixed absent/null vs nominated
unavailable and optional bit index. No raw row values or actual repair advice.

Example two rows each require two missing fields, threshold1: masks 3 and12
are minimal sufficient. A distinct equal-bound fixture with two singly
eligible rows and two redundant nominations has masks1 and2. Thus equal
support extrema do not imply equal availability-certificate structure.
The fixed independent tests use exhaustive subset/superset comparisons
rather than immediate neighbors; 28 seeded small fixtures plus normal,
boundary, refusal, named stratum, and dependency tamper/cache controls.
Explicit zero-threshold/empty and impossible cases included.

Exact reviewed source dependencies are embedded in ZIP only, preflight
all literal byte/size SHA pins before activating C from the same buffer.
C and A have own nested literal validated loaders. Trusted interpreter,
entrypoint and controlled extracted root required; no hostile concurrent
filesystem or kernel guarantee. Do not run unknown code.
No inference of actual availability, correlation, causal effect, selection
or remediation; no registered native/live product route.

From extracted root:
```sh
cd portable_lattice/l06/availability-certificates
python3 -B test_certificates.py
python3 -I -B availability_certificates.py < example.json | cmp - example.expected.json
```
