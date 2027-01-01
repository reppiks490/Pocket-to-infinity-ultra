# L10 V4 H — explicit conditional change-pair membership

Fixed offline synthetic diagnostic on actual original G conditional
rate-support receipt. G supplies support cardinality and extrema, not
whether a particular caller-nominated two-metric change pair appears
inside its conditioned hypothetical model. This operation does not
alter original C metric constraints, choose an assignment, return
actual rate values, infer actual eligibility/population or rank anyone.
It is not a population survey, probability, forecast or advice.

Exact input {conditional_request,conditional_stdout_sha256,target_pairs}.
conditional_request exact original G with F/C/B/A pins and explicit
three eligibility cardinality intervals. Pin is SHA256 of actual G
canonical sorted compact ASCII JSON stdout including LF, fixed exact
G.audit recomputed and full output matched. 1..8 distinct explicit
target_pairs, each ordered two literal reduced rational strings in
metric declaration order, [-1,1] inclusive, at most nine numerator and
denominator digits, canonical Fraction spelling, no 0/1, -0, decimal,
integer token substitution, or duplicate. No raw targets echoed;
per-query ordinal and exact canonical target pair SHA256 bind the
caller nomination. Hashes may be guessable, not privacy protection;
synthetic non-sensitive inputs only.

Independently build literal per-wave eligible, invited, complete and
partial-response sets; direct set intersections reconstruct hypothetical
rates for each explicit shared-variable and wave-specific occurrence
subset combination, with same declared shared bit across two waves.
No G contribution/vector helper reuse: exact set/Fraction semantics,
all original four metrics supported, no choice. Up to4096 assignments.
Check actual G full assignment count, conditioned assignment/stratum
counts, all original group/constraint conjunction tallies (including
undefined), all six per-coordinate support summary counts/extrema and
joint-defined paired support cardinalities with independent results.
This is one exact actual source model/conditional window, not an
independent product of rate sets or alteration of constraint inputs.

Only within the jointly-defined subset, for every caller pair count
both matching, first-only, second-only and neither. Preserve separately
the number of assignments where at least one change undefined, never
impute zero. First/second marginal counts sum both + corresponding only.
Exact conservation for every query. Both positive marginal counts but
no simultaneous hit distinguished as marginally_supported_joint_absent;
same model empty_condition and joint_undefined_only distinguish lack
of conditioned assignments from actual mathematical zero denominator.
Conditioned partial_joint_defined retained. Query statuses are support
descriptions not recommendations or actual observed rates. No
unrequested tuples, actual IDs, raw row data, concrete bits, assignments
or values output; no adjustment/optimization, eligibility inference,
population, rankings, likelihood, provider or native/registry/deploy.

Falsifier exact existing diagonal conditional model { (0,0), (1/2,1/2) }:
both marginal target coordinates 0 and 1/2 individually occur but
nominated cross pair (0,1/2) has zero joint hits and one first-only,
one second-only. Target (0,0) has exactly one joint hit. Tests include
partial joint undefined versus no condition (and exact query cap8),
zero eligible denominator, canonical fraction and duplicate/stale/
shape refusal, six independently per-wave Cartesian/Fraction seeded
small cases, actual 4096 model and conditioned216 assignments, eight
benign dependency marker refusals before any activation. Eight new
test methods and three fixed CLI fixtures (holes, empty, undefined);
no previous method credit.

Bounds wrapper raw/canonical <=1MiB+4096, nested G<=1MiB+2048 and
all original caps, 12 linked/occurrence bits, 4096 assignments,
125 strata, 5000 roster, exactly two metric groups. Strict UTF8,
duplicate-key and original numeric-token grammar; malformed/overlimit
or wrong producer pin refuses sanitized exit2/no stdout. All eight
exact literal runtime lengths/SHA preflight before compiling held G
bytes; nested reviewed F/C/B/A checked literal loaders unchanged.
Trusted interpreter/OS/stdlib required, not hostile sandbox. No
arbitrary source dispatch, installs, network, external source or
actual data access. Local source-only prior to root review.

Exact #138 parent d87ce518c609e21c093c562e0fbfc6f52bcc1b36; observed main
4b675a95af455ea347fd87db9b169e8325baa289. Exact prior G readback ZIP
SHA 8682e6a54e78fa8c6ae3cdacc93d001737f28e3d4f993ddf3d88dd5df27c807c.
Eight unchanged original runtime source files embedded only. No lead,
held, native, main or production changes.

Replay:
    P=portable_lattice/l10/conditional-pair-membership
    sha256sum -c "$P/SHA256SUMS"
    python -B "$P/test_membership.py"
    for x in holes empty undefined; do
      python -I -B "$P/membership.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done
