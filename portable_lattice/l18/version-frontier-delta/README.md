# L18-V3-E — exact two-version declared group target region comparison

Fixed synthetic offline consumer of actual L18-V3-C for TWO independently
supplied explicit scenarios. A counts original source support, B hypothetical
tolerance expansion, C declared group frontier, D nominated single-group
omission from one original. This compares the locations of target-compatible
coordinates across two separately declared versions, not a derived omission,
source pooling, time inference, tolerance widening, actual measurement,
source truth, reliability/ranking, inferred dependence/independence, actual
source exclusion or deployment.

Exact request {old,new,target_k}. Each old/new object exactly
{scenario_revision_id,frontier_request,receipt_sha256}. scenario_revision_id
is a distinct caller-provided literal nonblank bounded (original C label)
scenario/version identifier, NOT inferred from timestamp or source claim
revision. frontier_request actual C envelope group_id, claims, source_groups.
receipt_sha256 canonical ASCII compact sorted-key JSON SHA256 of full actual
C receipt (no LF). Actual C recompute both independently, full expected
receipt digest validation before comparison. Context must match literally:
measurement_id, unit, window_start, window_end. Closed numeric measurement
bounds supplied as original exact finite decimal strings (up to 32 integral
and 32 fractional digits), no conversion. Source claims have source-scoped
revision_id; if same literal source_id/revision_id occurs on both sides,
numeric closed bounds must match exactly (decimal spelling differences
allowed); conflicting reuse refuses. Different source revisions may change
bounds; distinct scenario labels do not establish historical chronology or
actual revision authenticity. Separate C source→declared dependence group
mappings are allowed to differ between scenarios; never pool their sources
or groups, never infer actual independence. Output each crosswalk separately.
Target_k canonical positive decimal string 1..64, not JSON number; a target
greater than maximum on either or both sides returns exact empty qualifying
region(s), not unavailability. Each actual C scenario has at least two
supplied sources (may be same declared group).

Independently recompute each scenario own closed endpoint points and midpoint
open spans, exact Fraction membership from original intervals and group
mapping. Cross-check actual C source maximum/all source-set maximum
intersections, maximum distinct declared group count, every maximum
connected region and its exact source/revision/group member witness on each
atom, canonical input SHA and declared crosswalk. Then union both sets of
endpoints (at most 256 positions, 511 atoms). At every exact closed point
and following open span, compute independent old and new active declared
group sets, cardinalities, target ≥k separately. Every finite-hull atom
has exactly one class:
- both: target supported in old and new
- old_only: target only old
- new_only: target only new
- neither: target supported neither side
A midpoint rational is exact witness of constant membership in one open
span; endpoints evaluated independently, including touching singleton.
No claim from pooled groups or same group name across sides. Outside finite
hull both supports zero, hence neither for positive k; infinite outside
is not enumerated or included in finite width counts.

Output every common point/open-span atom with separate old/new group labels
and counts, exact reduced Fraction endpoints and midpoint witness, class.
Per-class maximal connected components built as consecutive qualifying atoms,
with explicit lower_closed/upper_closed flags. Old-only/new-only/neither
can have open or half-open components; never represent subtraction as closed
interval by mistake. Both intersection and single-scenario target sets are
closed finite unions, exact inclusion flags independently checked. Empty C
target support exact [] (no unsupported source comparison masquerading as
zero). Counts by class closed-point atoms/open-span atoms and summed
coordinate_width (exact Fraction string in the literal measurement unit,
not elapsed duration, probability or confidence). Width zero may still
contain closed singleton coordinates; retain endpoints. Finite class atom
counts and widths conserve common hull; never blend source/group support
into one score or recommend version/measurement preference. Source and
group labels/digests remain potentially sensitive; no source truth or privacy
claim. No underlying row modifications or actual removal.

Bounds: inherited exact C 2..64 sources per side, own ≤128 distinct endpoint
positions/255 atoms per side, 2MiB each C request, original context/label/
decimal/scalar strict validation. New ≤256 distinct common endpoints and
511 point/open atoms, ≤16384 cumulative old+new listed group memberships,
outer raw/canonical JSON ≤4MiB and output ≤4MiB incl LF. Fixed target k
positive ≤64. Strict duplicate-key UTF8 JSON, no numeric JSON tokens,
malformed/duplicate/context/reused revision/digest/overlimit refusals
sanitized stderr exit2 and no partial stdout. Exact source closure preflight
all four literal dependency size/SHA before activating held reviewed C
bytes; C's reviewed A/bounds/root same-byte fixed import gate checks nested
closure, no caller-selected executable/path, generic dispatch, network,
cache activation, provider, native registry or deployment. Trusted
interpreter/stdlib/OS required, not hostile-runtime sandbox. No loose source
overwrite; exact original dependencies in this standalone verified ZIP.

From extracted root:
```sh
sha256sum -c portable_lattice/l18/version-frontier-delta/SHA256SUMS
python -B -m unittest -v portable_lattice.l18.version-frontier-delta.test_version_delta
python -I -B portable_lattice/l18/version-frontier-delta/version_frontier_delta.py < portable_lattice/l18/version-frontier-delta/example.json | cmp - portable_lattice/l18/version-frontier-delta/example.expected.json
```
Actual fixed fixture old distinct A/B [0,1], new A/B [1,2], target2; maximum2
both unchanged, intersection singleton 1 width0, old-only [0,1), new-only
(1,2]. Independent falsifier disjoint [0,1] vs [2,3] both max2, no target
intersection. 8 new methods incl 90 independent direct Fraction + exhaustive
one-source-per-group target intersection union cases, exact extreme decimal
points, same revision numeric equivalence vs conflicting reuse, separate
group mapping, open components and singleton, actual C CLI receipts, actual
511 atom positive and dense 16384 member cap refusal, 4MiB raw exact/+1,
all four literal dependency changed/missing markers refused before
activation. No additional credit for repeated C. Claim #1 8256367052,
#148 exact parent b228783c153ff14d235221db2b5a0c82b83a8f6a, main observed
a353303aa621969524b840c0998b0d26e821f20d. Source-only synthetic, no live
provider/actual measurement/inferred truth, registry/native/merge/deploy.
