# L20-V4-E7: one exact three-wave common cohort, two adjacent paired audits

Fixed practical extension of E5 (known two-wave pairing) and E6
(full-eligibility conditional Boolean model): use the *same* explicit
eligible baseline cohort present in all three supplied chronological
known repeat waves for both adjacent comparisons. Two pair-specific
eligible denominators may differ from the triple denominator, even if
their counts are equal across two panels. Neither proves triple support.
No cumulative/held archive substitution and no all-family claim.

Input exactly {panel_request,panel_stdout_sha256,compatibility,ordinary_pairs}.
panel_request unchanged actual L12-J (with actual original C equality
constraints, G/B/A/root source pins); digest SHA256 of its exact compact
sorted ASCII stdout with LF. compatibility exactly
{"mode":"fully_reported_three_wave_common_to_adjacent_pairs"}.
Actual J always runs once on a valid outer request. Only a fully reported
baseline roster with exactly three selected waves and three repeat
targets chronological in supplied selected-wave order, actual original
C conjunction TRUE, and positive common-eligible count qualifies.
Unknown selected cells (even if J hypothetical envelope gives a unique
denominator), extra/nonmatching model, false or undefined original
conjunction, or zero triple denominator yield explicit L12-only
withheld classification. ordinary_pairs MUST be null in withheld cases;
no L06 run or invented projection. Unknown/incompatible context is null,
not zero. Known false-conjunction or zero-support input retains its
exact known aggregate profile, no projected row list.

Independent reconstruction from exact supplied panel records builds
own eligible/observed sets and triple intersection, checks eight
eligibility masks, own/pairwise eligible counts, three common observed
numerators and all-three observed, plus complete singleton J
all-admissible and original-conjunction-true profile/support/undefined
semantics. No output IDs or raw rows. Anonymous aggregate/digest is not
privacy guarantee; synthetic non-sensitive only.

Qualified ordinary_pairs is exactly two entries in adjacent chronological
order, each {request,stdout_sha256}; request unchanged L06-I actual
paired Boolean discordance. Independently project only roster members
explicitly eligible in ALL three waves, sorted by literal supplied
Unicode roster ID. Each adjacent pair uses one anonymous full Boolean
row per such member, observed true/false, never omit, invent or encode
ineligible as false. Both pair snapshots must match exact same cohort
and ordinal representation. Caller nested A request required_columns=[],
two literal candidates left_outcome then right_outcome cost0, one
triple_common stratum minimum_complete0, explicit exact row list; H
analyses literal left/right and singleton matching outcome columns, and
explicit caller reference weight1 in the sole stratum (no inferred
weights). Caller binds actual A and H digests inside I request and each
actual I stdout digest. Both supplied projections checked before either
I invocation. No automatic digest repair or alternate selection.

Independent raw Boolean contingency table TT/TF/FT/FF for each pair,
actual I per-stratum membership and outcome state, pooled and reference
cells/rates, exact denominators, left/right numerator, discordance and
right-minus-left Fraction signs are reconciled against J's same-cohort
profile. One I per adjacent pair, two actual invocations if matched,
and L12/J one; not full product integration or execution authorization.
No need for caller inference from pair counts. Falsifier III,IOO,OIO,OOI
versus OOO,OII,IOI,IIO: each own eligible2, each pair1, triple0 versus1.
Mixed OMO,OOI,IOO gives pairwise [2,1,2] but common denominator1 for both
adjacent pairs, signed -1 then +1; no policy recommendation.

Exact ten reviewed runtime files: six J dependencies including J itself
from immutable #139 11f0798eba3405544e31fb22e2aa5a2b2b311efb source ZIP
36293 bytes SHA 6f1394c138775c271de736de24c34c49f9c703dcc44232e3695877f1451d77fb,
and four I files from immutable #124 ce2edd48e8bd5269b6bc6bd7b54e1a07f146b1d4
source ZIP 28607 bytes SHA 03bc7d71645f58dc56befe129879261dbe260155d0b3bb10fa652df0c4ef5e2e,
Git blob 48efbb52d66362d1f142baffb0ee2a623da6045e (both actual remote bytes
matched). Each exact original runtime length/SHA checked once, same
buffers staged in temporary private tree; only fixed J or I CLI with
-I -B, reduced env, deadline150s each and inherited nested deadlines.
Trusted interpreter/stdlib/OS/workspace parents, not hostile sandbox.
Dependency preflight not execution of withheld consumer. No arbitrary
dispatch, network/provider, install, credentials, activation, trade,
actual data, merge/deploy or inference of eligibility/identity, dropout,
population, probability, assignment or causation.

Inherited roster<=64, panel <=8 unknown cells, actual J/C limits. Outer
raw/canonical cap 1.5MiB+16KiB, nested J 512KiB+1024, I 512KiB,
bounded output1MiB and producer stdout4MiB+1; strict UTF8, unique keys,
bounded integer metadata, no float/NaN. Invalid shape/projection/digest
or pin refusal exit2 static stderr/no stdout. No partial receipt.
Seven new test methods, six seeded direct row oracle controls, actual64
roster, pairwise/triple falsifier, mixed O/M, unknown/false/extra/empty
withheld, valid-rebound wrong cohort and orientation, dependency marker
ten exact gates, stale digest, Boolean weight and duplicate-key refusal.
Four fixed exact CLI fixtures, no repeated upstream method credit.

Local design approved and preregistered, pending exact root review.
#150 parent1d8111a865b71eefd78600143710d2e8e97e3a0a, main0359cc67963d70792794bb57d6944eaaf76f3589,
#244 bc9bcd9a27f99f8e374bfca8d2707c20e5b957c6. No public claim/write yet.

    P=portable_lattice/l20/compositional-acceptance-v2/slice-e7
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_slice_e7.py"
    for n in example-pairwise-only example-triple-common example-unknown example-false; do
      python3 -I -B "$P/slice_e7.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done
