# L18 V3-C: declared dependence-group compatibility frontier

Fixed offline exact arithmetic for supplied closed measurement intervals.
Original L18-V3-A counts distinct literal sources; this additional
producer counts distinct **caller-declared dependence groups** represented
at a coordinate. More sources in the same declared group cannot inflate
group support. Group declarations do not establish actual dependence,
independence, reliability, confidence, probability, truth, actual
exclusion/ranking or data completeness. No input bounds or sources are
changed; no live data/provider, registry, native operation or deployment.

Run from verified standalone source archive root:

```sh
python -B -m portable_lattice.l18.dependence-frontier.group_frontier < portable_lattice/l18/dependence-frontier/example.json
python -B -m unittest -v portable_lattice.l18.dependence-frontier.test_groups
```

Input exactly group_id, claims, source_groups. Group_id and claims
are exact original A same-context envelope: measurement_id, literal unit,
canonical UTC second-resolution half-open observation window, unique
source_id and one explicit source-scoped revision_id, finite exact decimal
string lower/upper bound, closed [lower,upper]. No unit conversion or
inferred chronology. Original A actual frontier first validates all input
claims including unique source, same context, noninverted bounds. Source
group crosswalk exactly one object {source_id,dependence_group_id} for
**each and only** supplied distinct source, literal validated labels
(1..128 UTF-8 byte nonblank), no missing/extra/repeated mapping or inferred
group assignment. Multiple different sources may share one declared
group. Top-level group_id is a comparison context label, distinct from
the caller's dependence_group_id declarations. No actual identity or
relationship verification.

For each distinct exact endpoint x, include starts and ends to obtain the
closed-point active source set. Then remove ends before the following
open span (x,next); its active source set is constant, with exact rational
midpoint witness. A group contributes one if at least one declared
source in it covers that coordinate. Endpoint and open-span atoms are
exact, no floating arithmetic. Maximum group support is attained at
a closed endpoint; every maximum open atom's endpoints also attain
that maximum. Merge touching maximum-support atoms into every maximal
connected closed region, preserving all disjoint ties. Within a
connected maximum region the group-ID set is constant (otherwise a
shared closed boundary would support the union and exceed maximum),
while active **sources within a group can change**; the ordered point/
open-span witnesses retain exact active source/revision memberships per
atom. Fraction strings are reduced rational integer or numerator/
denominator; midpoint exact even when outside original decimal scale.
Original A source-maximum regions retained with their original canonical
decimal endpoints. Exact source-count maxima and all tied source-set
intersections derived from this sweep independently cross-check actual
A results; include full original A canonical receipt SHA.

Output includes maximum distinct supplied sources vs maximum distinct
declared groups, declared group count, all maximum group regions and atom
witnesses, exact caller crosswalk and canonical ordered input SHA,
count of declared groups not simultaneously represented (not a proposal
to remove any source/group). Multi-group compatibility means at least 2
groups represented at one mathematical coordinate; **not evidence of
independent corroboration, truthful measurements or reliable groups**.
A single declared group with many sources can have group support 1.
Source identities, group labels and digests may be sensitive; no
external assertions, no private data in published synthetic fixtures.

Example A1 [0,1], A2 [1,2] in group A, B [0,2] in group B: source
maximum 3 at x=1, group maximum 2 across full [0,2]; exact source
membership changes at the touching endpoint. Adding A3 [0,1] as another
distinct source in A increases original max source count to 4, not group
maximum. Separate example multiple same-group sources at x=0 can produce
source maximum there while two distinct groups at x=2 produce group
maximum there. No score blend or choosing a winner.

Bounds: 2..64 original A claims, <=128 distinct endpoint positions,
<=255 point/open atoms, <=16384 cumulative listed witness-source
memberships, 2 MiB raw and canonical JSON input and 4 MiB output.
Original L18 exact finite decimal-string domain (up to 32 integral and
32 fractional digits, no exponent); no JSON numeric tokens. Strict UTF-8,
duplicate key/invalid context/crosswalk/refusal exits2 sanitized stderr
JSON/no stdout. Valid single group, all disjoint or tied region reports
return exit0. Witness labels exact and bounded; no exponential subset
enumeration in production.

Fixed literal reconcile.py, intervals/bounds_audit.py, frontier/frontier.py
length/SHA and symlink preflight **all before activation**; compile same
reviewed bytes using fixed private modules and exact local import edges,
fixed standard library names and local inert sys.path view. No arbitrary
module search, input code or second source read. Dependency gate identity
under trusted interpreter/entrypoint, not sandboxing hostile interpreter
or filesystem. Altered/missing dependency refuses before activation;
benign marker not executed. Exact source pins and original A archive
recorded in manifest.

Verification includes 120 seeded independent exhaustive group-subset and
Cartesian one-source-per-group intersection-oracle cases, independent
endpoint/midpoint active-source witness enumeration and permutation,
within-group duplicate-source counterexample, source-max vs group-max
location, all-disjoint/touching and tiny/large exact rationals, actual
64 sources/255 atoms and 2 MiB wire acceptance/refusals, witness/output
caps, exact separate A CLI receipt and all dependency gate controls.
Static machine evidence only; no L19 changes or host claim.
