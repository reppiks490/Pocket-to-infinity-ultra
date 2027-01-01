# L09-V4-B · Range-class-qualified supplied point mask runs

A fixed cross-family source contract: actually verify L03-V4-B explicit
range/point reconciliation and L09-V4-A masked declared envelope runs,
then **subdivide only their identical explicitly supplied unique on-grid
point label mask** by mathematical L03-A forced-at-maximum vs optional
membership. No uncertain range, maximum matching witness, absent forced
point, timestamp imputation, actual observation or capacity/load measurement
creates a mask label. Forced does NOT mean higher quality, reliability,
causal importance or confidence. Both classes are mathematical properties
of caller declared range feasibility, not real observations. No realized
overload, outage/recovery, operational resilience, recommended action,
allocation, scheduling, dispatch or simultaneous scenario attainability.

Input exact {reconciliation_request,reconciliation_stdout_sha256,
masked_runs_request,masked_runs_stdout_sha256}; original L03-V4-B and
L09-V4-A exact envelopes. Every receipt SHA includes final LF of actual
producer stdout. Explicit complete unique literal caller ID roster and
half-open range membership are validated by B. Project supplied points
from the caller's declared ID roster order, requiring the complete H
grid request (start/end/step/timestamp sequence) to equal that exact
projection, not merely same occupancy counts or timestamp multiset.
No source identity inference or optional ID matching. Actual exact
root grid raw stdout SHA equals B's point pin; canonical ASCII sorted
compact JSON digest without newline of that actual result separately
equals H's grid receipt pin. B, M, verified A, root and H all actually
run on fixed literal reviewed sources. A's exact stdout pin is B's
original range pin, M/H exact unchanged nested receipt links.
Eight exact source files checked length/SHA before any activation,
same held bytes privately staged; no caller-selected paths or generic
dispatch. Trusted interpreter, stdlib, OS; pinning not sandbox.

Independent integer UTC offsets and exact supplied multiplicity;
duplicates, missing, off-grid and out-of-window never label a bucket.
Cross-check B class counts with actual A statuses and exact supplied
distinct points. Only unique labels use actual A forced/optional
classification; uncoverable can never be supplied aligned. A maximum
shortfall and forced-not-supplied counts retained separately; never
converted into duration or unknown/missing measurements.
Independently reconstruct elementary cells via clipped grid points,
demand and schedule boundaries and direct supplied declared demand sums,
exactly match actual H full cell list. No dense-second expansion in
production. Within each class, separate guaranteed-only status and
guaranteed-plus-possible envelope status, join only adjacent accepted
cells; a class change, duplicate/missing, unknown capacity or excluded
status breaks that class run. Unknown remains separate, not zero.
Verify merged across-class whole-mask run endpoints/durations and sums
exactly equal actual M whole-mask result; class-specific known/unknown
durations conserve M. The class-specific threshold counts need NOT sum
to whole-mask threshold counts (cross-class run may be split).

Output: B exact range/point aggregate counts, two classes with known
and unknown labeled duration seconds, guaranteed and possible-envelope
contiguous run endpoints in zero-based seconds, counts, summed and
longest durations, exact duration fractions over each class's known
declared scope (null when none), inherited caller minimum-duration
threshold counts and durations. No IDs, timestamps, raw source rows,
measured values or selected assignments. Entire masked scope unchanged.
A point labels a bucket solely under explicit H contract: does not
show full bucket observed or measured capacity and load.

Falsifier: grid0,1,2 in [0,3), explicitly supplied points0,1 and same
declared guaranteed overload all three seconds. Two ranges each [0,3)
make both supplied unique labels optional at maximum2; singleton
ranges [0,1),[1,2) make them forced at maximum2 and point2 uncoverable.
Same exact H/M receipt; class run of length2 moves optional→forced,
not actual timing or capacity change. Additional controls mixed class,
forced-at-max absent from true mask, clipped terminal bucket, duplicate,
unknown and possible status, same count wrong exact projection, empty
scope, stale receipt/malformed wire and benign changed-source refusal.
10 methods, 6 seeded independent small exhaustive range matching and
dense second controls within one method, actual 64 sparse buckets
spanning 2,023,833,600 seconds (no dense production). Two fixed exact
CLI fixtures, no prior producer methods recredited.

Caps: B ≤64 ranges and expected points, nested original A/B requests
bounded 262144/524288 bytes respectively, M ≤525312 canonical bytes,
H≤524288 bytes, ≤128 demand intervals/64 schedule spans/512 elementary
cells; root ≤1048576 bytes. Outer wire/output ≤1049600 bytes inclusive,
strict UTF8 duplicate/float/negative-zero metadata refusal. Fixed
60-second per reviewed CLI timeout, actual nested producer limits.
Any mismatched input/receipt/source or invalid producer result exits2
sanitized stderr/no stdout. Valid zero/null reports exit0. No source
truth, real measurement, registry/native/merge/deploy.

From clean extraction:
    P=portable_lattice/l09/range-qualified-mask-runs
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_qualified.py"
    python3 -I -B "$P/qualified_runs.py" < "$P/example.optional.json" | cmp - "$P/example.optional.expected.json"
    python3 -I -B "$P/qualified_runs.py" < "$P/example.forced.json" | cmp - "$P/example.forced.expected.json"

Original exact source pins #109 d077160ca92814f9567a0f2e0c5ca21f676deab7
and #125 217dd87d8ff5874ee972a7d1cebde472e0c672bd. Original dependency
copies embedded ZIP only (shared L03 grid root exact byte identity).
