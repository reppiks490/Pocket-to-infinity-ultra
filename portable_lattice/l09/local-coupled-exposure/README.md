# L09-V3-D — Local overload exposure under declared global coupling

Fixed offline mathematical consumer of the exact original L09-V3-C
coupled-capacity audit. Original C reports globally attainable metric
tuples over supplied finite choices/rules; this D computes local known
span exposure and joint local/global support, including local possibilities
that cannot coexist in a single declared scenario. It is not a prediction,
actual allocation, recommended capacity, live dispatch, probability,
statistical frequency, or measured source truth.

Request exact keys coupled_request (exact original C request), 
coupled_receipt_sha256 (canonical exact C output hash without terminating
LF), nominated_ordinals (0..8 distinct integers, original zero-based known
schedule ordinal positions). Nominations may be in any order, output sorted.
Unknown schedule gaps cannot be nominated. The original C input has explicit
units, A request, binding_sha256/receipt_sha256, finite sorted choices for
uncertain schedule spans and explicit equality or duration-weighted budget
rules. Original C validates domain and recomputes actual pinned A audit,
binding, exact A receipt and per-feasible-scenario fixed-capacity A replay.
D recomputes actual exact C and rejects stale/incorrect caller C digest.

After C qualifies the request, D independently partitions the supplied
integer half-open window via direct clipped demand endpoints and known
capacity schedule boundaries, sums weighted loads without a time-grid
expansion and keeps unknown capacity coverage separate with correctly
conserved duration and demand-unit-time. Independently enumerates explicit
choice product and tests the same declared equality/budget conjunctions.
For every feasible combination and every known span, compute duration with
strict load>capacity, exact total deficit max(0,load-capacity)*duration,
unused max(0,capacity-load)*duration, capacity times duration; equality is
not overload. Verify local demand+unused=capacity+deficit. Sum across spans
for global tuple (null global metrics if no known duration). Complete
global joint tuple multiplicity map must equal actual C output and exact
candidate/feasible/rejected/replay counts. No scenario is silently dropped.

Per known schedule span report exact supplied start/end/duration,
demand-unit-time, duration which is overloaded in every feasible
combination (guaranteed), some but not all (possible-only), no feasible
combination (never), and inclusive possible duration (guaranteed plus
possible-only). The first three sum to span duration when feasibility
exists. Per-span metric min/max are exact attainable over the finite
constrained set, not independent envelope endpoints. Separately report
count of combinations with positive overload duration and count with zero.
No feasible combination means exposure, metric bounds and event counts
are null, not zero or a guarantee. Unknown duration/demand kept separate;
no capacity/deficit assumed zero for unknown coverage. If no known domain
or no feasible combinations, global max overload and possible union null.

For every nominated span report exact joint local and global four-metric
tuple counts (with local has_overload boolean), not just marginal
extrema. Their global projection must independently equal C's complete
joint count map. For each unordered nominated pair, count combinations
with both spans having positive overload duration, first-only, second-only,
neither. This is an event in a single capacity scenario, NOT simultaneous
temporal overlap (known schedule spans cannot overlap). Pair classification
jointly_possible, both_possible_never_joint, only_one_possible,
neither_possible; null if no feasible combinations. Aggregate counts
refer only to distinct enumerated caller scenarios; no probability
weights or real-world frequency. No hypothetical scenario recommendation
or chosen capacities emitted. Metric quantities serialized as exact
decimal integer strings, durations/cell counters as JSON integers bounded
by original signed 32-bit endpoint domain and scenario cap.

Example from original C: two disjoint known one-unit spans each load 4,
capacity 0 or8, shared capacity-unit-time budget exactly8; an additional
unknown unit with demand4. Two feasible combinations; each known span
could overload, neither guaranteed; possible duration union2, but global
maximum actual mathematical overload duration1. Pair counts both0,
first_only1, second_only1, neither0. Original C global tuple count2,
nominated local/global exact supports separate which span overloads.
No actual allocation or calendar assumption despite the literal unit label.
Impossible equality+budget case yields infeasible nulls.

Original C caps 128 demand intervals,64 known schedule spans,6 uncertain
spans,64 candidate combinations,8 rules; original A signed endpoint and
weight bounds. D additionally ≤8 nominated ordinals (28 unordered pairs),
524288 raw input bytes,2MiB output inclusive LF. Strict UTF8, unique JSON
keys, integer-only numeric tokens outside literal decimal strings, exact
required shape; invalid input returns exit2 fixed stderr and no stdout.
No silent truncation. Time-unit exact integer arithmetic without expanding
large ranges. Actual fixed scenario C can refuse its original output cap
before D performs analysis. No arbitrary dispatch or external input files.

Pinned exact #125 C head fde41338cf087172dcd1147ac9e94538fa10126f
source ZIP SHA256 6622be9948a287b73dd7c36ef4447228d5da524ebf96353b596ede09c0f0fb12,
blob 59851eabc39584a6dbf54b28c66e3f4ac78faffc, verified immutable remote
extraction. C coupled_capacity.py 10914B SHA256
20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713
blob 43cb15bd1346652425d03ba9727ab37ebc81b582, A envelope.py 9560B SHA256
787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89,
root interval_ledger.py 6380B SHA256
8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309.
All three literal source lengths/SHA checked before C activation, then
compile exact C buffer; original C independently rechecks and compiles
its A source, A rechecks original root. No input-selected code location
or pyc import of project dependencies. Trusted entrypoint/interpreter/
stdlib/OS required; not sandboxing. Unchanged dependencies only inside ZIP.

Eight actual test methods, 40 independently generated tiny integer-unit
finite scenarios including infeasibility, per-span local metrics/exposure,
joint local/global counts and pair event oracle; exact fixture proves
local possible union > global max, empty and unknown, fixed equality
(non-overload), actual 64 combinations/8 nominations and 9 refusal,
signed 32-bit extreme span exact integer product >2^53, stale binding
and C digest, duplicate/unknown/boolean nominations, strict wire 524288
/+1, benign modified dependency marker refused for all three. Representative
red before CLI existed; path strings sanitized only. Clean ZIP:

    sha256sum -c SHA256SUMS
    python3 -I -B portable_lattice/l09/local-coupled-exposure/local_exposure.py < portable_lattice/l09/local-coupled-exposure/example.json | cmp - portable_lattice/l09/local-coupled-exposure/example.expected.json
    (cd portable_lattice/l09/local-coupled-exposure && python3 -B -m unittest -v test_exposure.py)

Claim #1 comment 8255276216, observed main
0bcc074ff0f2324b7a62b0a78949816978a2679d.
No registry/native, full-project suite, main/host integration, or deployment.
