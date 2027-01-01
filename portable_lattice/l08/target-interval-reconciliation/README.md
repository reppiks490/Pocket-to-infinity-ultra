# L08-V3-G — explicit target reporting interval reconciliation

Fixed offline exact integer arithmetic on two caller-supplied selected
complete many-to-one maps from one explicit typed source domain with
finite integer source bounds. Input exact C common_request and expected
full canonical C receipt SHA-256 (compact sorted ASCII JSON/no LF),
target_intervals object before/after, each exactly one {category,lower,
upper} closed nonnegative integer interval for every corresponding
literal target, must contain that side's supplied original exact total.
Explicit shared total_mass_interval {lower,upper}, must contain both
original side declared total sums. No automatic relaxation or inferred
mapping, actual source count/assignment, recommendation, mutation,
source truth, registry or native route. Shared total interval may be
exact when caller explicitly sets equal endpoints; no implicit total
mass alignment. Separate target vocabularies remain separate.

Actual pinned C verifies both exact B inputs, same shared source
bounds and canonical C receipt. Independently reconstruct typed
map and count every bounded source vector (<=256), exact projection
conservation. Distinct bool/int/real/string, no negative real zero
alias, same selected version/domain as C; all intervals explicit,
no inferred version or target alignment. Exact C baseline per-side
and common support counts and source coordinate attainable extrema
crosschecked internally, never emitted. For each same vector,
check explicit interval membership separately per version AND
shared total mass interval, and both jointly. Original exact sets
subset of interval sets because caller bounds contain both totals.
Report before/after/joint exact and interval vector counts,
newly admitted counts, aggregate attainable total mass bounds,
typed target coordinate extrema and number of distinct projected
target tuples in each applicable domain; paired target tuple count
joint only. No actual target tuple, latent source vector, source
coordinate label/value, choice or recommendation. Null bounds when
infeasible; exact count zero distinct from zero observed mass.
Extrema may come from different vectors, not selected distribution.
No probability, ranking or actual estimate.

Falsifier three binary source categories, before a+b→x,c→y and after
a+c→x,b→y, each exact totals x0,y1 individually feasible, jointly
none. Caller both version target intervals [0,1] with explicit fixed
total1 admits three common vectors. Narrow original exact intervals
still admit none; no automatic widening proposed. Separate differing
original total case, exact large mass above 2^53, typed bool/int/real/
string, interval missing/duplicate/negative-zero refusal. Nine
actual tests incl16 independent direct seeded projection controls
verify all aggregate target bounds/counts and paired tuple counts,
full256 cap, anonymous no source label output and benign tamper.

Inherited C cap6 source and target categories,256 candidate vectors;
each target count bound 0..2^63−1, shared aggregate total bound
0..6*(2^63−1), all sums exact integers (no float conversion).
524288-byte raw+canonical input,262144-byte output. Strict reviewed
C/B parser, duplicate keys and invalid domain refuse exit2 no stdout.
All three literal reviewed source bytes preflight length/SHA before
same-buffer C activation; C/B nested fixed gates. Trusted interpreter,
entrypoint and controlled extraction, no hostile runtime sandbox or
arbitrary dispatch. Synthetic only; known 623-character gateway
discrepancy remains under existing route owner, not addressed here.

From verified extraction:
```sh
cd portable_lattice/l08/target-interval-reconciliation
python3 -B test_intervals.py
python3 -I -B interval_reconciliation.py < example.json | cmp - example.expected.json
```
