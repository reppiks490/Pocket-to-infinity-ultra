# L06 V4-S — unchanged quality-contract regression report
Fixed offline synthetic descriptive comparison of two supplied original
L06-R quality contract reports under exactly unchanged caller literal
column policies and explicit stratum correspondence. A definite contract
regression is not a numerical change alone, and loss of sufficient evidence
is not a proved regression. Before/after labels describe only caller's
designated snapshots; no actual source chronology, row identity, causal
effect, source completeness, population, selection, repair, recommendation,
authorization or operational action.

Input exactly {before,after,stratum_pairs}. Before and after each exactly
{request,stdout_sha256}, unchanged actual R request and SHA256 of its
complete canonical compact sorted ASCII stdout INCLUDING LF. R original
bounds of 256 rows, 1..8 columns, 1..8 strata each, original canonical
<=1MiB each; outer raw/canonical <=2MiB+4096; strict UTF8, duplicate-key,
finite-number grammar, literal integer <=17 chars, no integer -0, real
lexical <=512 chars. Exact ordered columns with all original declared
policies canonical byte equality incl allowed type order; no remapping,
relaxation or new policy. stratum_pairs is explicit 1..8 complete bijection
of one-based {before_stratum_ordinal,after_stratum_ordinal}, with exact
same literal min_rows and min_joint_conforming_fraction on each paired
slot. Input pair order determines output neutral ordinal only. Different
independent row arrays and exact partitions may be supplied; no entity
alignment, cohort continuity or identity inferred from ordinal correlation.

Three exact original literal runtime lengths/SHA preflight before activation;
same checked data staged in fresh private tree, exact original R CLI twice
-I -B, minimal environment and fixed timeout; verify complete actual stdout
digest and actual request digest, original source pre/post unchanged.
Source pins in SOURCE_PINS, original R and L06 root, landed original L01,
unmodified. Trusted OS/interpreter/stdlib, not hostile runtime sandbox.
Independent full per-row typed states and support masks, actual R per-field
counts, type counts, exact rate values, eligibility floor, all-observed and
joint-conforming counts, clause flags, per-stratum/overall dispositions and
withheld reasons all matched. No capped witnesses or inferred row matching.

Each paired stratum and original clause (absent, null, disallowed observed
type, joint conforming) has before/after met/not_met/withheld and exact
transition label. Met→not_met is definite_regression; not_met→met
definite_recovery. Met/not_met→withheld retain distinct evidence-loss
labels, withheld→met/not_met newly_qualified labels distinct; stable states
retained. Output overall actual R state transition separately; full 3×3
anonymous clause and stratum transition matrices, exact conservation.
Clause signed numerator/denominator differences; absent/null/joint
denominator all stratum rows, disallowed-type descriptive ratio denominator
observed type count (never implies original type test fractional tolerance).
Positive denominators yield exact reduced rational rate and signed delta
only if both defined, else null. Rate remains descriptive when original
minimum-row floor causes withholding; never equates rate movement with
qualification change. Per-column observed-type count delta and per-stratum
row-count delta; original withheld reasons preserved. No raw field names,
IDs, record values or ordinal membership, only neutral pair/column
ordinals, counts/rates/statuses, request and actual receipt hashes.
Hashes may be guessable; synthetic non-sensitive qualification only.

Falsifier overall not_met→not_met, two explicitly paired strata show one
definite regression and one definite recovery. Met→withheld from missing
minimum support isn't regression and withheld→met isn't recovery. Same
absent count but denominator changes exact fraction and crosses caller
cap. Bool/int/real typed disallowed evidence → zero observed type support
withholds, signed type counts retained. Reordered strata explicit correct
bijection only. Eight seeded independent typed Fraction/count/matrix
oracles, 256-row boundary, stale receipt, changed literal policy,
malformed correspondence, malformed JSON and three valid-request exact
DEPENDENCY_MISMATCH marker refusals. Eight new test methods, five
exact fixture comparisons; prior upstream methods not new credit.

Replay:
    P=portable_lattice/l06/quality-contract-regression
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_regression.py"
    for x in opposite-transitions evidence-withheld denominator-change reordered typed-withheld; do
        python3 -I -B "$P/regression.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, exact #124 parent 84277d1ebfff23506f78992eec34dd42f4d84856,
canonical main4ff1dbeb0317518c67649ebd606c37cbd8c9fac3. No public claim/write,
held input, network/provider, install, native/registry/merge/deployment.
