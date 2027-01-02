# L12 V4-P — shared-horizon reporting-history evidence contract
Fixed offline synthetic consumer of two actual L12-N reporting coverage
receipts under distinct explicitly supplied selected horizons of the SAME
literal supplied roster/wave/record/stratum data. No across-source entity
matching, actual eligibility/population inference, actual dropout,
hypothetical completion, inferred missing state, selection, repair or
authorization. Original N reports per-wave reporting and one-horizon
complete known histories; per-horizon margins do not determine common
complete history across their union.

Input exactly {left,right,contract}; each side exactly {request,stdout_sha256},
unchanged N request and complete actual canonical compact sorted ASCII
stdout SHA256 INCLUDING LF. Literal canonical exact equality of roster,
declared waves, complete explicit records (array order included), and
ordered exhaustive disjoint strata plus original complete-history policy.
Distinct selected wave arrays each 1..8 in declared order (N validates).
Common selected wave contracts must be identical canonical bytes; exclusive
wave contracts remain explicit in each original N. No automatically
selected or inferred wave. Original N caps 256 roster,16 declared waves,
4096 records,8 strata; union<=16 waves, direct states<=256×16 per literal
roster. Original N canonical<=1MiB each; outer raw/canonical<=2MiB+4096;
strict UTF8, duplicate keys, integer metadata only, lexical<=12, no -0.
Common caller contract exactly {min_joint_known_count,min_joint_known_of_roster,
min_joint_all_observed_of_joint_known}; positive integer 1..256 common
known-count evidence floor; exact fractions {numerator,denominator},
integers 0<=num<=den<=1e9, den>0. Malformed input, mismatched literal
source/contract, stale actual receipt refuses exit2/no stdout.

Three reviewed immutable literal source lengths and SHA preflight before
activation, exact original N and original B/attrition staged privately,
fixed actual N CLI twice -I -B, minimal environment, fixed timeout and
nested original fixed checks. Exact entire actual stdout hashes and
input hashes, original staged source bytes unchanged before cleanup.
Trusted OS/interpreter/stdlib, not hostile-runtime sandbox. SOURCE_PINS
lists exact source refs/blobs/size/SHA; no input-selected code or path.

Independent direct literal record lookup over one explicit roster and
selected waves. O eligible observed, M eligible missing, I explicitly
ineligible, U unknown/unreported. Per horizon exactly three classes:
all_observed (all selected waves O), complete_known_not_all_observed
(no U, at least one I/M), unknown_in_history (at least one U). Full
anonymous 3×3 joint table per named stratum; exact per-horizon known
and observed margins, union complete known and all observed counts
verified against separate direct union traversal. Joint observed subset
of joint known, no imputed state or eligibility. Compare independent
per-horizon history-known counts and actual N original history clause
flag, actual wave 4-state counts/denominators/rates and evidence floor
flags, and never-reported contribution. Only original N history clause
status echoed separately, not original N whole/wave statuses.
Overlap and each exclusive wave-set anonymous known/all observed counts
and roster fractions; if that wave set empty return null, not vacuous
known or observed pass. Nonempty wave set with empty roster gives zero
counts, undefined fractions.

Joint known-history fraction denominator entire explicit stratum
roster. Joint all-observed fraction denominator jointly complete
known-history roster: this includes known I/M, so is NOT an eligible
observation rate, probability or population parameter. Empty roster
withholds known-history threshold; observation condition withheld when
joint known zero or below positive caller floor, descriptive conditional
fraction retained if defined. Exact rational threshold checks; definite
failed clause not_met, else withheld if any unavailable, otherwise met.
Global same precedence across named strata, no pooling override. Output
only anonymous stratum ordinal, counts/3×3 history matrices, wave-set
size, exact rates/flags, request and actual receipt digests. No raw IDs,
wave labels, literal state histories, individual witnesses or values.
Digests may be guessable: synthetic non-sensitive qualification only.

Falsifier two selected sets W1/W2 and W2/W3, two members both reported W2.
Left and right complete-known1/2 and overlap known2 in both supplied
examples. Same member known all three gives joint complete-known1;
different members cover exclusive waves separately gives joint0.
Original marginal known-history criteria alone cannot prove common union
support. Explicit ineligible/missing states still complete-known but
not O, no inference of dropout; disjoint horizons null overlap, contained
horizon null exclusive set, empty roster and below-floor withholding.
Six seeded independent full 3×3/direct Fraction oracles, actual 256 roster
×16 union wave bound (two 8-wave disjoint sets) with 0 reported records,
and distinct actual full 4096-record boundary with explicit O/M/I states
across both 8-wave horizons and two strata. The full boundary gives joint
known 128 each, jointly all observed 128 vs0, met vs not_met. Exact stratum
length checked before pairing oracle results. Mismatched valid literal
records/policies/stale receipt refusal and three valid-input exact dependency
mismatch marker refusals. Eight distinct new methods and six exact
CLI fixtures; no repeated upstream credit.

Replay:
    P=portable_lattice/l12/shared-horizon-reporting-contract
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_horizon.py"
    for x in coincident disjoint-support known-not-observed disjoint-horizons subset empty; do
        python3 -I -B "$P/horizon_contract.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, exact #139 cab90ab878a12647974b958d314e4ac16f8608e0
and observed main dcabf7e0aa55198de4f5d6f46f90fa487e927455. No public
claim/write, held source, network/provider, installs, native/registry,
merge/deployment.
