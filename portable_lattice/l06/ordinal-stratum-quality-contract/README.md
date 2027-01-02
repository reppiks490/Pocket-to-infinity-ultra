# L06 V4-R — ordinal-stratum typed quality contract
Fixed offline synthetic supplied-data evidence classification. Distinguishes
absent versus null under separate limits, observed-value type conformance,
and the joint share of rows where every nominated field is nonnull AND its
type is allowed. No optimization, column choice, population inference,
imputation, repair, source completeness, operational decision or authority.

Input exactly {rows,columns,strata}. At most 256 flat scalar rows, 1..8
explicit ordered distinct nominated columns, 1..8 ordered strata. Each
column exactly {name,max_absent_fraction,max_null_fraction,allowed_observed_types}.
Name literal UTF8 <=128 bytes; allowed types explicit distinct nonempty
subset of boolean, integer, real, string. Fractions exactly
{numerator,denominator}, integers 0<=numerator<=denominator<=1e9, denominator
positive. Each stratum exactly {row_ordinals,min_rows,min_joint_conforming_fraction}.
row_ordinals explicit zero-based integers, disjoint exhaustive partition
of the supplied single array, no duplicate/unknown/missing ordinal, no
inferred group or automatic choice. Empty strata allowed, minimum rows
explicit integer 1..256. All nominated and supplied field keys <=128
distinct across whole array; actual original L06 validates every source
field incl unselected, original scalar bounds apply. Raw/canonical <=1MiB.
Strict UTF8/duplicate keys/nonfinite refusal, outer integer -0 refused,
integer lexical <=17, real lexical <=512 (explicit narrower transport).
Signed real zero remains real, not integer; false/empty string/zero observed.

Two immutable literal source size/SHA pins validated before activation,
compile exact same checked original buffers. Fixed actual original L06
report per stratum, including full selected 3-state patterns; fixed actual
landed original L01 compare(empty, neutral projected rows) per stratum,
using after-profile only, not claiming a time/snapshot comparison. Compare
actual L06 full ordered pattern counts and all column count margins against
independent direct row states. Actual L01 exact typed after counts matched
against independent typed counts for each selected column. Entirely absent
column not emitted by L01; still explicit denominator and absence count
checked via actual L06. Compute exact joint conforming mask directly;
verify it cannot exceed actual L06 all-observed pattern. Bind canonical
request and each entire actual producer report SHA256 (canonical compact
ASCII sorted, no LF), separately verified through both original CLIs.
No input-dependent module/path/dispatch, registry/native/activation,
hostile-runtime sandbox claim, network/install/deploy.

Exact cross multiplication for each caller max absent/null fraction and
min joint conforming fraction. A type clause means no observed disallowed
types but NO observed values is withheld, not a vacuous pass. All clauses
withheld if n below min, including zero rows. Count/rate evidence retained
where defined; zero denominator yields null, positive zero numerator
is real zero. Sufficient stratum with a definite failed clause not_met;
otherwise withheld if any type clause unavailable, otherwise met.
Global not_met when any definite named stratum failure; else withheld if
any stratum withheld; otherwise met. Every original named stratum counts
separately. No pooled average or reweighting can override a failed/withheld
stratum. Output stratum/column ordinals, observed anonymous counts/rates,
clause/disposition flags and digests only (no field names, raw values or
row ordinals). Digests may be guessable; synthetic non-sensitive only.

Falsifiers: identical unobserved mass but absence versus null yields
different exact clause status; all observed true/zero/real/empty text
distinguished, disallowed real fails despite full observed support.
Equal per-column counts but zero versus positive joint typed support.
Zero observed type evidence under otherwise permissive limits withheld.
Below-min positive and empty stratum both withheld; no inferred missingness.
Independent Fraction oracle checks 16 seeded observed data contracts,
256-row accepted and 257 refusal, malformed partition/fractions/type
sets/unsupported unselected nested row, exact input and actual original
CLI receipt hashes, two valid-request benign dependency marker refusals.
Eight new tests, four exact CLI fixtures, no repeated upstream test credit.

Replay:
    P=portable_lattice/l06/ordinal-stratum-quality-contract
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_contract.py"
    for x in absent-null joint typed withheld; do
        python3 -I -B "$P/quality_contract.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, no public claim/write. Original #124 parent
c576e0e730d37a71f8634749bf7c6823845a8693 and landed L01 canonical main
011cbe27458cff3c8bfc8f6a593c21090e6f4c08. No held variant.
