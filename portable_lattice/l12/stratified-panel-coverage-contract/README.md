# L12 V4-N — declared roster strata reporting coverage contract
Fixed offline synthetic descriptive panel coverage contract. Original B
explicit roster/cohort evidence and original attrition's reported-ID scope
are actual fixed upstream audits. Complete known reporting history means
every selected wave has an explicit supplied record, including ineligible;
it is not complete eligibility nor complete observation. No hypothetical
completion, missing-value imputation, inferred eligibility or identity,
permanent dropout, population inference, selection, authority or action.

Input exactly {roster,waves,selected_waves,records,strata,wave_contracts}.
Original B literal roster IDs unique and declared waves unique, nonblank
UTF8<=128 bytes; selected_waves 1..8 ordered distinct declared waves in
their explicit original order. Roster <=256, declared 1..16 waves, <=4096
literal original attrition records (id,wave,eligible,observed actual Boolean);
duplicate or unknown IDs/waves, observation while ineligible refuse.
Members without records remain unknown. Every record at unselected waves
is still validated and affects reported-ever status, never chosen-wave
state. Outer raw/canonical <=1MiB; strict JSON duplicate key, UTF8, no
float/exponent/negative-zero metadata, integers lexical <=12.

Explicit strata ordered 1..8 each {roster_ordinals,
min_complete_known_history_of_roster}; ordinals zero-based literal roster
positions, disjoint exhaustive partition incl declared empties, no inferred
stratum or duplicate/omitted/unknown ordinal. Explicit wave_contracts
one entry per selected wave in that same order {wave,min_reported_of_roster,
min_known_eligible_rows,min_observed_of_known_eligible}. Minimum known
eligible count exact 1..256 evidence floor, not an imputed denominator.
All fractions exact {numerator,denominator}: integer 0<=num<=den<=1e9,
den>0. Conditions are caller declared, never chosen by tool.

Two immutable literal reviewed source sizes/SHA verified before activation.
Stage exact checked original B and attrition bytes in one isolated temporary
namespace tree, actual literal B module invocation -B -E -s -S so original
namespace import finds only that local reviewed source plus trusted stdlib;
root original fixed -I -B -S path invocation, minimal environment.
Source identity not a hostile runtime sandbox. Both actual complete report
digests per stratum canonical sorted compact ASCII JSON without LF; B's
original attrition digest must equal separately recomputed root receipt.
Validate B roster counts, original reported-only universe, actual full
selected state vectors and observed/all-eligible flags, actual per-wave
four-state counts, never-reported unknown contribution, root known
eligible denominator and observation numerator. Independent direct lookup
of supplied literal record states and history membership, no capped
witnesses or hypothetical inference. Private staged source bytes verified
unchanged before cleanup. Actual original receipts' raw IDs not emitted.

Reported coverage denominator whole explicit stratum roster, numerator
eligible_observed + eligible_missing + ineligible. Observation denominator
only explicit known eligible (O+M); numerator O. Unknown never treated as
missing eligible or ineligible. Per-wave reporting threshold evaluated
when roster nonempty, actual observation threshold withheld if zero or
positive below caller known-eligible evidence floor; preserve observed
conditional rate if denominator positive, zero denominator null. Complete
known history numerator count of supplied roster members having all
selected wave states known (O/M/I, no U) over that stratum roster. Empty
roster all clauses null, positive zero fractions distinct. Exact integer
cross products for limits; positive sufficiently supported criteria
met/not_met, unknown withheld. Definite failed clause precedence, otherwise
withheld if any clause null, otherwise met. Overall same precedence over
all named strata; no pooling can override a stratum. Output anonymous
stratum/wave ordinals and counts/rates/flags, actual upstream/request hashes,
no labels, record IDs or individual histories. Digests may be guessable:
synthetic non-sensitive qualification only.

Falsifier: two roster members, two selected waves, one reported observed
per wave. Same person supplied in both has one complete known history;
different persons supplied has none, violates explicit history requirement.
All explicitly ineligible 100% reporting and complete known histories
but observation denominator zero and observation clause withheld; unknown
distinct from eligible missing; below positive floor withheld. Unselected
actual record affects never-reported but not selected states. Ten seeded
direct Fraction oracle contracts, 256 roster boundary/257 refusal,
malformed roster/partition/wave/record/threshold cases, actual supplier
CLI full report digest checks, two valid-request marker tamper refusals.
Eight new methods, four exact CLI fixtures; original producer tests not
new credit. No actual source or native/registry/merge/deployment.

Replay:
    P=portable_lattice/l12/stratified-panel-coverage-contract
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_coverage.py"
    for x in history-met history-fail ineligible-withheld mixed-strata; do
        python3 -I -B "$P/coverage_contract.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, no public claim/write. Exact #139 parent
c6eba1399055419102733ea96cf5c584b264efb4, main observed
011cbe27458cff3c8bfc8f6a593c21090e6f4c08. Original B and original attrition
unchanged, no held material.
