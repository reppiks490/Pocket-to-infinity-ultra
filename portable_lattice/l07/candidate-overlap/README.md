# L07-V3-E — nominated child same-snapshot candidate overlap

Fixed offline synthetic comparison of shared declared ambiguity candidate
identity sets and bridge→terminal incidence edges between two caller nominated
children, separately on each supplied snapshot. D compares each child before
and after; E compares two children on each same snapshot. No claim of selected
match, causal relationship, conflict repair, join, shared physical record,
source truth, inferred identity, mutation, ranking or remediation.

Input exactly {delta, delta_sha256, pairs}. delta original D request with
actual C/B/A receipts and exact same supplied child roster and two declared
bridge/terminal snapshots. delta_sha256 full actual D canonical ASCII JSON
SHA (sorted compact keys, no LF). Recompute actual D and C, bind full report
digests/impact hashes; C recomputes B/A original FK receipts. No caller
supplied precomputed set/count accepted.

pairs array 1..8 unordered nominations, each exactly two distinct lowercase
64-hex child declared identity digests. Identity digest algorithm is C's
canonical hash of exact typed tuple under explicit child identity fields.
Resolve each digest to exactly one globally unique declared child in full
supplied same roster; unknown, duplicate pair (including reversal), same
child twice or hash ambiguity refuses entire request. Sort each pair and
pair list by digest to define deterministic left/right. No inferred identity.
For each nominated child require actual D comparison qualified (both snapshots
ambiguous first hop, every bridge and terminal identity globally valid, each
candidate path with at least one terminal). Otherwise withhold whole pair
both snapshots and report reasons rather than compare partial sets. Recover
full exact typed sets from actual C candidate ordinals using D's verified
identity gate; independently reconcile actual D retained + removed/added
digest witnesses and side totals. Set intersections use full typed identity
tuples, not hashes or row ordinals. Bridge IDs and terminal IDs separate,
typed bool/int/real/string and signed zero distinct, literal string,
ordered composite keys. Candidate edges are exact typed bridge,terminal
tuples. For each side report left/right/shared/left-only/right-only/union
cardinalities and digest witnesses for shared and exclusive sets. All
conservation equations checked. Report before→after shared-count delta for
each type; not proof of actual selected paths. Child actual terminal remains
blocked_upstream when compared; no row payload or raw ID emitted. Digests
are not anonymization/authentication, synthetic labels only.

Fixture: two children have separate two-bridge sets, each convergent_unique
and terminal set size1 both snapshots. Before both converge to same terminal
candidate T, after second child converges to U; shared terminal count1→0
while all individual marginal candidate counts and convergence classes stay
same. Separate fixture nominates distinct child identities with same lookup
reference: exact shared bridge/terminal/edge candidates exist, actual
terminal remains blocked, no selection inferred.

Inherited actual C/D/A/B/FK caps, max 256 rows per table, 4096 candidate
bridges and 8192 terminal incidences both sides, strict validated scalar
domain. E raw/canonical input <=1MiB, output <=4MiB, <=8 nominations.
Fail closed malformed/digest/cap/transport sanitized exit2 no stdout.
Validated diagnostic exit0, including withheld pair. All five exact literal
dependency source SHA/length preflight before activating held D bytes;
D/C/B/A independently verify and compile reviewed nested sources. Five benign
marker controls verify refusal before activation. Trusted interpreter/stdlib/
OS required, no hostile filesystem or concurrent modification claim.
No native, registry, deployment or external calls.

11 new methods, 100 seeded independent direct set-intersection graph controls
(two snapshots each), typed bool/int identity, order, exact witness, pair8/9
boundary, malformed/digest, five marker refusals. 2 new fixed actual CLI
fixtures. Repeated D11/1 and C8/1 separately, not new methods. Test-first
missing module red. Claim #1 8256621533, #123 parent
a7e56721e06453ff008478d20abe397550214d78.

Replay:
```sh
sha256sum -c portable_lattice/l07/candidate-overlap/SHA256SUMS
python -B portable_lattice/l07/candidate-overlap/test_overlap.py
python -I -B portable_lattice/l07/candidate-overlap/overlap.py < portable_lattice/l07/candidate-overlap/example.terminal.json | cmp - portable_lattice/l07/candidate-overlap/example.terminal.expected.json
python -I -B portable_lattice/l07/candidate-overlap/overlap.py < portable_lattice/l07/candidate-overlap/example.shared-edges.json | cmp - portable_lattice/l07/candidate-overlap/example.shared-edges.expected.json
python -B portable_lattice/l07/candidate-delta/test_candidate_delta.py
python -B -m unittest portable_lattice.l07.ambiguity-explanation.test_ambiguity
```
