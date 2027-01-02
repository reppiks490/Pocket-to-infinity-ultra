# L12 V3-C — exact cross-horizon joint threshold feasibility

Original L12-B reports per-horizon support pairs and extrema under caller
explicit equality of eligibility among genuinely unknown selected cells.
It does not assert that independently possible target outcomes across
different selected waves/modes occur in the same full hypothetical
completion. This fixed count-only diagnostic supplies that joint support,
not actual eligibility, dropout, actual observation, probability, model
of missingness, source completeness or selection recommendation.

Run from checked extracted source ZIP root:

    python -I -B portable_lattice/l12/cross-horizon-joint/cross_horizon.py < portable_lattice/l12/cross-horizon-joint/example.json
    python -I -B portable_lattice/l12/cross-horizon-joint/test_joint.py -v

Input exactly coupled_request (actual original L12-B panel + equality_groups),
targets (2..4 explicit caller-ordered unique selected-wave/mode pairs).
Each target exactly wave, mode (repeat, by_horizon, continuous),
measure (observed_count, eligible_count, eligible_ratio), op (<, <=, ==,
>=, >), value (signed exact integer or fraction string, numerator absolute
<=1e9, positive denominator <=1e9; count measure requires integral rational).
No decimals, exponent, plus sign, leading zero other than zero, whitespace,
float numeric tokens or numeric JSON metadata. Equal rational values
normalize to exact reduced rational; threshold outside attainable scope
is valid and can be infeasible. Duplicate target wave/mode, unknown wave,
ambiguous group, wrong shape/cap, invalid Unicode, unapproved numeric
tokens, malformed or duplicate-key JSON refuse with exit2 sanitized
stderr/no partial stdout. All inherited B/A limits, 512KiB wrapper raw
and canonical, 4MiB output, 30-second pinned B CLI deadline.

Actual reviewed B validates all supplied records/roster/waves, selected
subsequence, unique genuine U cells of original equality clauses (transitive
overlap permitted), fixed known O/M/I state vectors, maximum eight selected
U cells. This consumer independently reconstructs O/M/I/U states from
explicit supplied records against sorted supplied roster and verifies
B state vectors. Unreported selected cells may hypothetically be any O
(eligible and observed), M (eligible and missing), I (ineligible); known
fixed. Independently enumerate the original full Cartesian 3^U choices
(max 6561) rather than B's union-find component product. Filter each
completion by original explicit equality groups: all referenced cells have
same eligibility (O/M vs I), not necessarily same observation; overlap
inherits transitivity. No coupling inferred, no unselected gap assumed.

For each complete hypothetical vector, separately evaluate each explicit
target's selected prefix:
- repeat = observed/eligible at named wave;
- by_horizon = observed/eligible at least once in selected prefix;
- continuous = observed/eligible at every selected prefix wave.
These are exact observed/eligible counts over the supplied baseline
roster, not actual respondent status, and no unselected wave imputation.

Aggregate distinct ordered tuple of observed/eligible pairs across all
targets with exact completion multiplicity, and target values (count or
reduced ratio text; null undefined when ratio denominator zero). Verify
total independent/coupled completions and every selected target's
independent/coupled support projection and excluded pairs against actual
B per-horizon support. Every joint vector includes independent boolean
constraint results per target (null if undefined) and conjunction status
(null if any target undefined, never silently false or zero).
Report classification feasible if some all-defined full completion
satisfies every target, infeasible if all-defined exist but none satisfy,
undefined_only otherwise. Per-target own-defined/undefined and
satisfying-own-defined counts and satisfying-among-all-defined counts
are separate, avoiding misleading marginal comparison across undefined
supports. Joint count and all-defined nonsatisfying count conserved;
undefined joint count = union of undefined targets. Explicit all-
individually-attainable-among-all-defined-but-jointly-impossible flag;
also own-defined individually attainable flag. No actual respondent
IDs, O/M/I assignments, inferred state or preferred assignment output;
caller wave labels and digests remain visible and potentially sensitive.

Falsifier: one supplied ID, two selected waves with no supplied records
(both U), explicit equality between those two cells. 9 independent
completions; 5 coupled. Target W1 repeat observed_count==1 and W2 repeat
eligible_count==0 each individually attainable (2 and 1 completions
respectively) but joint impossible because eligibility equality excludes
the O/I combination. Remove caller equality: exactly 1 satisfies both.
Ratio case one unknown first wave, known observed second, repeat-first
eligible ratio1 vs continuous-second eligible ratio0; individually
attainable among defined completions but mutually impossible, one
undefined completion separate. Empty roster can leave all-defined
scope unavailable even where a count target is defined at zero.

Independent oracle uses direct sets of IDs by observed/eligible wave and
Cartesian enumeration to check every joint vector, projection, exact
rational values and individual/joint count, 25 seeded tiny cases,
8 U -> 6561 exact boundary, overlapping groups, four targets, ratio
undefined own-vs-all-defined, explicitly skipped waves, malformed
targets/caps, exact actual B raw stdout hash and no raw ID echo. Three
disposable same-length source tamper/missing tests refuse before any
activation; exact restored output matches. Generated cases are not
extra test methods.

Trust boundary: three exact hard-coded dependency paths, lengths and SHA,
bounded size+1 reads of all before any activation. Only same verified
bytes staged to fresh private temp directory; fixed literal Python -I -B
actual B CLI with reduced environment. B itself binds exact reviewed
A and root. No request-controlled source/module/path, generic dispatch,
network/provider, extra install, registry, native or deployment activity.
Trusted interpreter/stdlib/OS required, not a hostile-host sandbox.
Originals embedded only in this source ZIP; no loose replacement.
