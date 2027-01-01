# L06 V4-T — observed panel delivery and quality evidence reconciliation
Fixed offline synthetic cross-lane report over actual original L06-S
quality regression and L12-O panel reporting regression. Equal descriptive
rates under those original contracts do not establish that eligible
observed roster members have delivered analytic rows. This new fixed
consumer reconciles caller explicit same-side row links against one named
selected panel wave and compares anonymous delivery evidence. No inferred
entity identity, individual linkage beyond caller assertion, actual
cohort turnover, chronology, eligibility, source truth/completeness,
population, missing row imputation, repair, selection or authority.

Input exactly {quality,panel,selected_wave_ordinal,pair_map,before_links,
after_links,contract}. quality and panel each exactly {request,stdout_sha256}
with original S or O request and full actual canonical compact sorted ASCII
stdout SHA256 INCLUDING LF. selected_wave_ordinal one-based explicit
original O selected wave; O already enforces same literal waves/contracts.
pair_map ordered 1..8 complete bijection of {quality_pair_ordinal,
panel_pair_ordinal}, both one-based original pair slots. Both independent
supplied sides use this map; they may have different roster/row arrays and
different membership, as allowed by actual original S/O. No inferred
stratum name or record identity.

Each before_links/after_links exactly one entry for EACH supplied flat
row, {flat_row_ordinal,panel_roster_ordinal} zero-based exact integers.
Roster member unique per side and MUST have explicit eligible=true,
observed=true record at nominated selected wave, and belong to explicit
corresponding mapped stratum. Non-observed eligible missing, ineligible,
unknown, duplicate row/member, missing, out-of-range or crossed stratum
link refuses. Partial delivery permitted: observed member without a
supplied link is unreceived, not proven no row exists or nonconforming.
Links are explicit caller assertions about supplied rows, not independently
verified real-world identity. No cross-side entity correspondence.

Contract exact {min_observed_count,min_delivered_rows,
min_delivery_of_observed,min_joint_conforming_of_observed}. Two positive
integer support floors 1..256, fractions exact {numerator,denominator}
bounded int 0<=num<=den<=1e9, den>0. Original S/O bounds each source
256 rows/roster, max8 paired strata, O max16 declared/8 selected waves
and4096 explicit records, up to256 links per side. Each S/O canonical
<=2MiB+4096, this raw/canonical <=2*(2MiB+4096)+16384; strict UTF8,
duplicate keys, finite real lexical<=512, portable original typed input
contracts, integer length<=17, no integer -0. Malformed input or stale
actual receipt fails closed exit2 without partial stdout.

Eight exact immutable reviewed literal source sizes/SHA preflight before
activation; same checked original source bytes staged privately, actual
S and actual O fixed -I -B CLIs, minimal environment, literal deadlines
and original nested source checks. Full exact stdout digests and actual
request hash checked, private source bytes unchanged before cleanup.
Trusted OS/interpreter/stdlib, not hostile runtime sandbox. All original
sources unchanged and per-ref Git blob pins in SOURCE_PINS. No generic
dispatch, external access or unknown code.

Direct literal independent supplied panel record lookup at selected
wave, O explicit known-eligible E and observed O counts, direct flat
typed joint-conforming row mask Q among delivered D. Reconcile exact
S joint clause numerator/denominator/state and O observation clause
numerator/denominator/state, independently derive original separate
policy outcomes. Explicit link membership and complete flat set,
no repeated member, Q≤D≤O≤E; each stratum's linked count D and all flat
rows conserve, no borrowing across sides.

Output O/E actual original observed rate, D/O delivery coverage, Q/D
conditional delivered quality, Q/O verified conforming delivery lower
bound and conservative ceiling (Q+O-D)/O. Unreceived flat rows' quality
unknown, not assumed conforming or nonconforming. Ceiling means not-yet-
excluded conforming count on caller supplied observed roster, not actual
possibility distribution, population parameter, statistical inference or
sharp knowledge of unreceived rows. Unknown or unreported eligibility
excluded from O and E, no imputation. Zero denominators yield null, not a
zero rate. New common delivery clause exact comparison when observed
floor met. New quality clause withheld when observed or delivered floor
not met, otherwise met if lower meets threshold, not_met if even
conservative ceiling below threshold, otherwise withheld_unknown.
Only original S joint-conforming clause state and original O observation
clause state at the explicitly selected wave are preserved separately
and not overridden. This does not reproduce other original column,
wave or overall statuses. New thresholds are independent explicit
evidence requirements. Overall
definite failure precedence else withheld else met. Exact reduced rates
and signed changes only when both denominators positive, anonymous
count deltas and transition labels met→not_met definite_regression,
not_met→met definite_recovery, becoming withheld and newly evaluated
distinct. No IDs, raw names/values, source row/roster ordinals, labels,
or link lists emitted; explicit wave/pair ordinal and receipt hashes
only. Digests may be guessable; synthetic non-sensitive qualification.

Falsifier before E4/O2/D2/Q2 after E8/O4/D2/Q2: original O/E=1/2 and
Q/D=1 remain exact, but new delivery1→1/2 and verified conforming
bound [1,1]→[1/2,1], delivery regression while quality withheld under
threshold1. Known failing delivered Q1/D2/O4 ceiling3/4 fails, not
withheld. Zero observed vs positive observed no delivered, original
support withheld independent of new floors, explicit reordered pair
map, bad cross-stratum/non-observed/duplicate/missing/invalid links.
Three seeded independent direct literal count and Fraction policy oracles,
actual 256 row/roster/links boundary and 257-link refusal, all eight
valid-input dependency marker refusals. Nine distinct new methods,
including a selected-wave-2 regression: a member observed only at wave1
refuses a wave2 link while a distinct wave2-observed member binds on both
sides; changing selected wave back to wave1 with wave2 links refuses.
Five exact fixtures; no repeated upstream credit.

Replay:
    P=portable_lattice/l06/panel-observed-delivery-quality
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_delivery.py"
    for x in equal-rates-gap quality-ceiling-failure zero-delivery explicit-pair-map support-floors; do
        python3 -I -B "$P/delivery_quality.py" < "$P/$x.json" | cmp - "$P/$x.expected.json"
    done

Local preregistration, S #124 b6d224d84fe33dc3ee7bf42014e0d81fccf8a218,
O #139 cab90ab878a12647974b958d314e4ac16f8608e0, canonical main
dcabf7e0aa55198de4f5d6f46f90fa487e927455. No public claim/write, held
input, network/provider, install, native/registry/merge/deployment.
