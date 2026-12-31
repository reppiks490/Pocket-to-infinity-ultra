# L09-V3-F — explicitly paired finite schedule overload geometry

Fixed offline synthetic comparison of two actual L09-V3-E run geometry
receipts under ONE identical literal window/units/exact demand inventory;
each side may supply distinct known capacity schedule and its own
finite choices/rules. C is one finite coupled scenario model, D one
model local exposure events, E its known-domain contiguous runs; F
compares two separately validated models only under caller-declared
compatibility constraints linking explicit finite capacity values.
No inferred dependence, statistical probabilities, actual capacity,
dispatch, allocation, optimization, ranking, selection or recommendation.

Exact request: left/right each {run_request,run_receipt_sha256}, where
run_request is original E request (exact D and C supplied requests and
digests), pin SHA256 actual E canonical sorted compact ASCII JSON
without LF; pair_rules 1..8 exact objects 
{left_ordinal,right_ordinal,allowed_pairs:[{left_capacity,right_capacity},...]}.
Actual E audit recomputes actual D/C and all their source bindings,
then compare each caller exact E receipt digest. Original C requests
must use identical literal duration/demand unit labels and half-open
window and exact demand intervals (canonical sort by validated unique
ID, exact ID/start/end/weight equality; original array order irrelevant).
No unit conversion, approximate matching, or demand alignment inference.

Left/right ordinal specifies position in corresponding original known
schedule array (0-based). Must be valid known span, each side ordinal
used at most once across rules. Allowed pairs strictly lex sorted,
unique nonempty exact integer pairs within the explicitly supplied
C finite choices or singleton fixed capacity domain for each side.
At most 4096 pairs per rule, 1..8 rules, conjunction; no implicit
equality or independence claim outside literal paired model. Pair
rules may be permuted; hashed canonical by left/right ordinal. Matching
does not imply the left/right spans have the same absolute boundaries
or duration, only an explicit value compatibility condition. A zero
compatible set is a valid result, not malformed or source outage.
Individual C infeasibility preserved; no manufactured pairs.

Independently construct common clipped demand/schedule boundary cells
(no time-unit expansion), same weighted demand for both, classify
capacity-coverage partition both_known, left_only, right_only,
both_unknown and conserve full window and actual E known/unknown
margins. Independently enumerate each finite C allowed product and
filter actual internal equality/budget conjunctions, no original
enumeration helper. Compute each side's global integrated metric tuple
and maximal contiguous known-overload runs including boundary barrier
tags, compare complete exact E run-pattern multiplicities and
run metrics (run count, longest, first/last) and candidate/feasible
counts. Full C/D/A replays are recomputed via actual E; those are
not new tool credit. Then Cartesian of two *feasible* sets ≤4096,
filter explicit allowed pair relations. Candidate pair count refers to
this Cartesian, not invalid individual candidate choices.
Standalone feasible counts and exact independent global metric tuple
margins separately returned; compatible-pair left/right projected
tuple multiplicities returned separately (one scenario can participate
in multiple compatible pairs; these are pair counts, not independent
scenario counts, frequencies or probabilities).

For each compatible pair compare only both-known time cells: exact
duration statuses both_overload, left_only, right_only, neither_overload
under strict demand>capacity, four durations sum common-known coverage.
Deficit amounts computed on common known only, separate left and right
integrated deficit unit-time and respective deficits restricted to
both-overloaded cells; no pooled capacity, deficit, or source inference.
Maximal contiguous both-overload runs merge touching cells, break at
known nonoverload or unknown-on-either gap. This is mathematical
common supplied geometry, not actual onset/recovery. Aggregate exact
joint counts for left/right standalone full-domain global tuples,
common duration statuses, separate respective deficit totals and
both-overload run spans. No capacity vector or selected hypothetical
pair returned. No scenario pairing recommended. No common-known
coverage means comparison_available false, pair rows may still exist
with null common metrics and empty geometry; no compatible pairs
means empty joint rows, comparison_available false, standalone
margins remain. Unknown known-on-either area separately withheld, never
assumed zero capacity. Integrated quantities serialized exact decimal
strings; duration endpoints/counts exact integers.

Falsification fixtures: identical one-unit windows, load1, capacity0 or2
both sides. Standalone each has one positive overload and one zero.
Allowed (0,0),(2,2) links yield two pairs, both-overload1 in one pair
and neither1 in the other. Invert explicitly to (0,2),(2,0): two pairs,
one left-only1 and one right-only1, no both-overload. Exact same
standalone and compatible-pair projected margins but different
common geometry. No inferred correlation or real-world allocation.

Caps: each original E/C/D raw/canonical request ≤524288, C128 demand
intervals,64 known spans,6 uncertain spans,≤64 candidate combinations,
original signed32 endpoints and integer weights/capacity, ≤8 C rules;
F 1..8 one-to-one pair relations,≤4096 allowed value pairs each,
≤4096 candidate feasible Cartesian pairs; outer 2MiB raw,8MiB output
inclusive LF; strict UTF8 duplicate keys and original integer metadata
parser. Direct elementary boundary cell refinement from original
interval/schedule endpoints only, not duration-sized expansion. Output
cap refusal, no truncation. Invalid shape/digest/pair-domain/bounds
exit2 fixed stderr/no stdout. Valid no-pair/no-common reports distinct.

Exact #125 immutable parent E 7172524fc00925dd23605ec6c43a29d038b42a33
verified remote source ZIP SHA e35a2ebcd2136fe80a85791a7243a1c728aace4c9792794d6543dacf83b60031,
E source10315B SHA b42f8e0a63d70edab204c4854c07168491efc79a16d02ede9df853426be5b41a,
D9940B SHA e7231011c5fb36b9382b19389ea242c362708c8d10f88c1879a6e1171ee0528a,
C10914B SHA20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713,
A9560B SHA787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89,
root6380B SHA8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309.
Literal exact full five-source preflight before E exact-buffer compile, nested
reviewed loader gates recheck all exact source dependencies. No caller source
paths, no package cache. Trusted interpreter/stdlib/OS/entrypoint required;
not sandboxing. Dependencies embedded ZIP only, unchanged.

Seven actual methods,20 independent seeded tiny integer-grid pair enumeration/
global metric/duration/deficit/run geometry oracle controls, two exact
falsifier CLI fixtures, no common/no compatible pair, actual4096 pair
limit,2MiB/+1 raw, signed32 extreme duration and unit-time>2^53, wrong
exact demand, stale receipts and invalid domains/duplicates, five benign
tamper marker refusals. Representative red before CLI existed (paths
sanitized); test-only duplicate schedule keyword corrected, actual
no-common and no-pair cases ran green. No repeated upstream method credit.
Fresh extraction:

    sha256sum -c SHA256SUMS
    P=portable_lattice/l09/paired-coupled-overload
    for n in equal inverted; do python3 -I -B "$P/paired_overload.py" < "$P/example.$n.json" | cmp - "$P/example.$n.expected.json"; done
    (cd "$P" && python3 -B -m unittest -v test_paired.py)

Claim #1 8256784458 observed main a353303aa621969524b840c0998b0d26e821f20d.
No full-repo suite, actual source truth, main/host/native, registry or deploy.
