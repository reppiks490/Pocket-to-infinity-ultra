# L18-V3-H — explicit named paired-group conjunction support

Fixed synthetic offline diagnostic over actual F paired-group survival model.
F verifies each explicitly nominated old/new pair through exact same-context
scenario geometry; G reports anonymous support-cardinality windows. H
treats each caller-named query as a conjunction of explicitly nominated
existing pairs, computes their exact simultaneous support and mutually
exclusive query masks throughout the supplied finite hull. No automatic
query, alternative group assignment, source removal, ranking, reliability,
dependence/independence inference, probability, real measurement, source
truth, unit conversion or recommendation.

Input exactly {paired,paired_sha256,queries}, paired original L18-F
request with exact E two-version receipt and declared paired groups,
paired_sha256 full actual F canonical ASCII sorted compact JSON SHA
excluding LF. Recompute actual F/E/C/A original validated contexts
and bounds; exact full receipt pinned. Query array 1..8 objects exactly
{name,pairs}, literal original bounded nonblank query label unique,
each pairs list 1..8 distinct existing old/new pair declarations exactly
{old_group_id,new_group_id}, no inferred correspondence or missing pair.
Each query pair set distinct from other queries (no duplicate semantics
under two names). Sort query labels and sorted actual F pair-axis indices
to define bits. Axis hash binds full actual F nominated pair list, output
only query labels/pair indices, digests and aggregate geometry rather than
raw claims/IDs. Query true only if **all** its declared mapped pairs are
represented on both scenarios at that coordinate; no assumed true group
equivalence or pooling unmatched groups.

Independently rebuild exact source interval endpoints as Fraction, all
closed endpoint point atoms and open spans with rational midpoint. Direct
active group sets and pair status vector, counts, unmatched and original
atom geometry must match actual F. Per atom exact query bit mask; every
occupied mask emitted with point/open atom counts, coordinate width,
maximal connected components with open/closed boundary flags and isolated
closed singleton count. Unoccupied masks zero. Exact mask partition
conserves finite hull counts and widths. Per-query inclusive support and
all-query intersection return complete components and same exact totals;
these sets are closed finite unions because queries are conjunctions of
closed paired-group unions. Width zero may include a singleton coordinate;
empty region list means no support in supplied finite hull, not source
truth. Separate anonymous paired-cardinality histogram provides observable
marginal comparison, no combined score. No outside finite hull claim.
All widths exact reduced Fraction strings in literal original measurement
unit, not duration/probability/weights.

Falsifier: model1 exact paired sets {A,B} at x0 and {C,D} at x2;
model2 {A,C} at x0 and {B,D} at x2. Both have paired support count2 at
the exact same two points and each pair has one singleton, but named A+B
query qualifies one singleton vs empty. Same anonymous cardinality cannot
answer the named conjunction. Additional all-query singleton at touching
point, multi-source same-group disjoint intervals, and 40 independent
Fraction direct mask/width + literal intersection-oracle cases.

Inherited F/E/C/A exact decimal strings/contexts, <=64 sources per side,
<=64 explicit pairs, <=511 original atoms and upstream witness caps.
1..8 queries/1..8 pairs/query, <=256 nonempty occupied masks and 511
atom geometries, 4MiB raw/canonical input and output incl LF. Strict
duplicate JSON/UTF8/no numeric JSON tokens, malformed/duplicate/unknown
query/receipt/domain/cap refusal sanitized stderr exit2 no stdout. Exact
empty supports valid. Six literal reviewed source size/SHA preflight
before activating held F bytes; nested F/E/C original fixed loaders
independently verify and compile checked dependencies, no arbitrary code,
imports, dispatch, network, actual source/provider, held L19 dependency,
native/registry or deployment. Trusted interpreter/stdlib/OS required;
not hostile runtime/filesystem defense. Minimal ZIP six reviewed exact
runtime sources plus own source/test/fixtures/docs only.

10 new test methods, 40 independent seeded direct Fraction atom-mask and
literal query intersection oracles, multi-source disjoint support, exact
singleton, actual 511 atoms, 8 query/8 pair cap, malformed and six benign
dependency tamper markers. 2 actual fixed CLI fixtures. Actual F/E/C/A
called inside tests, no repeated upstream credit. Test-first missing
source red. Claim #1 8269752186, #148 exact parent e25849d8c12b9f42d8698cb59afcc817eccbbdf9.

Replay:
```sh
sha256sum -c portable_lattice/l18/named-pair-support/SHA256SUMS
python -B portable_lattice/l18/named-pair-support/test_named.py
for x in aligned crossed; do
 python -I -B portable_lattice/l18/named-pair-support/named.py < "portable_lattice/l18/named-pair-support/example.$x.json" | cmp - "portable_lattice/l18/named-pair-support/example.$x.expected.json"
done
```
