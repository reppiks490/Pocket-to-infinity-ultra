# L12 V4-O — panel reporting-contract regression
Fixed offline descriptive comparison of two supplied synthetic roster
reporting contracts, actual L12-N twice under identical literal wave
contracts and caller explicit stratum correspondence. Unlike M's hypothetical
refinement or N's single snapshot, compares qualified observed clause
states and actual descriptive denominators without inferring cohort
identity, eligibility, actual dropout, chronological change, individual
transitions, selection, causal effect, population inference or authority.

Input exactly {before,after,stratum_pairs}. Each side exactly
{request,stdout_sha256}, original complete N request and SHA256 of its
actual canonical compact sorted ASCII stdout INCLUDING LF. Require same
literal declared waves, selected ordered waves and all original wave
contracts via canonical byte equality. Each side has independently supplied
roster and disjoint exhaustive partition. stratum_pairs ordered complete
bijection of one-based {before_stratum_ordinal,after_stratum_ordinal};
same literal complete history fraction policy on paired slots. The caller
supplies correspondence, not inferred entity matching or chronology.
Original N caps 256 roster, 16 declared and 8 selected waves, 4096
records, 8 explicit strata per side, original canonical <=1MiB;
outer raw/canonical <=2MiB+4096. Strict UTF8, duplicate keys, number
metadata integer only, length<=12, no integer -0, original N bounds.
Malformed input, unmatched contract or stale actual pin refuse exit2
with no output.

Three exact literal reviewed runtime sizes/SHA verified before activation,
stage exact checked buffers in fresh private temporary source tree,
fixed actual N CLI twice -I -B, minimal environment and fixed deadline.
N original fixed B/attrition source closure retained. Check each full
actual N stdout hash and original request hash, original staged source
bytes unchanged before cleanup. Trusted OS/interpreter/stdlib; not a hostile
runtime sandbox. No arbitrary source/path/dispatch. Independent directly
reconstruct each supplied roster stratum from literal records with
O eligible observed, M eligible missing, I explicitly ineligible, U
unknown/not reported, per-wave exact direct counts and history support,
never-reported and original supplied record counts. Independently verify
every actual N reported+observed denominator/rate and threshold flag,
complete known history, observation withholding reason, and overall/stratum
disposition. All selected and declared labels validated upstream. No row
or identity matching; direct within-snapshot lookup uses only declared IDs.

Each paired stratum outputs anonymous roster, never-reported and supplied
record count deltas; each selected wave four-state signed count deltas
conserve total roster delta. Three clause metrics: complete known history
numerator over full explicit stratum roster; reporting numerator O+M+I
over full stratum roster; observation numerator O over explicitly known
eligible O+M only. Exact signed numerator/denominator deltas and reduced
rational descriptive rates, signed rate delta only where both denominators
positive. Zero denominator null, not numeric zero. A positive denominator
below actual caller minimum has defined descriptive rate but original
observation clause withheld, not a proved regression. Zero-known-eligible
and positive-below-min reasons preserved independently on both sides.
Complete known history includes explicit ineligible status; never
equivalent to eligible or observed history.

Met→not_met definite_regression; not_met→met definite_recovery; movement
to WITHHELD is loss of evidence from met or fail, not definite regression;
movement from WITHHELD is newly_met or newly_not_met, not recovery.
Stable states retained; separate actual overall N transition and complete
3×3 anonymous stratum/clauses matrices. No pooled averaging or policy
relaxation. Output only pair/wave ordinals, counts/rates/flags and exact
canonical request/upstream stdout hashes; no literal IDs, wave names,
individual record indices or histories. Hashes can be guessable; synthetic
non-sensitive qualification only.

Falsifiers overall not_met unchanged while two separate paired strata
show definite regression/recovery. Same observed 1/2 rate but actual
known eligible denominator 4→2 under unchanged minimum3 causes
became_withheld_from_met, NOT definite regression; separate reporting and
complete-history remain met. All ineligible vs positive insufficient
known eligible denominator keeps withheld but reasons distinct, not zero
rate. Unknown→ineligible count shift increases reporting coverage without
changing known eligible denominator; no individual state transition
assertion. Reordered stratum slots explicit matching, empty→positive
withheld→newly met; six seeded independent exact Fraction/count/matrix
oracles; 256-roster real boundary, stale actual receipt, changed valid
policy, malformed correspondence and three valid-input exact dependency
mismatch marker refusals. Eight new methods and five exact CLI fixtures;
no upstream methods counted as new.

Replay:
    P=portable_lattice/l12/panel-reporting-regression
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_regression.py"
    for x in opposite-transitions support-withheld zero-to-below-floor unknown-ineligible reordered; do
        python3 -I -B "$P/panel_regression.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, exact #139 parent98a833487a915c07f31edf5bdaa374133eca04f2,
observed main4ff1dbeb0317518c67649ebd606c37cbd8c9fac3. No public claim/write,
held source, network/provider, install, native/registry/merge/deployment.
