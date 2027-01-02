# L04-V3-D — joint same-rectangle availability

Fixed synthetic offline consumer of two actual exact L04-V3-C query
rectangle reports bound to the same original A effective × known
half-open UTC-second surface. C answers a single entity's allowed
selection question; D answers whether **both** separately nominated
distinct entities select within explicitly supplied allowed revision sets
on the same rectangular area, and where. D has no relation to B's
before/after identity delta or C2 custody composition. No inference,
identity resolution, arbitrary routing, chronology truth, probability,
source completeness, actual authorization, forecast or registry/native.

Input object exactly surface (original A bitemporal input), surface_sha256
(actual canonical A report hash), left/right each exactly entity_id,
allowed_revision_ids and receipt_sha256 (actual C canonical report
hash). Canonical compact ASCII-escaped JSON with sorted keys and no LF.
Two entity IDs distinct; C validates all original entity/allowed ID shapes
and uniqueness, empty sets and unknown entities valid. Unknown IDs do
not imply actual selection. Actual C recomputes A and verifies exact
caller surface pin, original source domains even future/outside rows,
then evaluates C per-cell target selection at actual A corner probes.
Both actual C outputs must match each caller-supplied receipt hash and
the same window and surface hash; never accepts caller-provided cells.
Raw revision payload and entity/revision identities never emitted;
query receipt hashes and status geometry only. Hashes aren't privacy,
external authentication or evidence of source truth.

Refine union of both actual C effective and known boundaries, independently
fill every elementary positive-area rectangle exactly once on each side
from C covers (gap or overlap refusal), no expansion over every second.
Status per side: allowed_selected, disallowed_selected, no_selection.
Full 3×3 matrix includes zero entries. Independent exact area
reconciliation row and column sums to actual left/right C totals;
sum both marginals=full supplied rectangle area. Area units seconds²
(product of two explicit UTC-second axes), not real time duration or
joint probability. Output bounded common cells with both statuses and
area; earliest pair-class witness corner (known then effective) or null
for empty classes. No selected IDs carried into output.

Jointly allowed area is matrix diagonal entry both allowed. Classification
all only when positive full area jointly allowed, none when positive
area with zero joint allowed, partial otherwise. On zero-width or
zero-height area, unavailable_zero_area (no vacuous guarantee),
matrix all zero and no cells/components/witnesses. Jointly allowed
components use edge-neighbor common grid connectivity only, never
diagonal touch/filled holes, each list of actual rectangular cell IDs,
exact component area, earliest integer corner witness. Components need
not be single rectangles or optimal decomposition; all cells/area
conserve exact joint allowed area. No arbitrary choice, raw source
payload, selected IDs, or output entity names. Synthetic only.

Two actual equal-marginal fixtures: 2 effective ×2 known seconds, both
entities have effective0 revision at known0 and correction at known1.
Disjoint: one allowed early and other allowed late, both allowed marginals2,
disallowed2 and no-selection0; joint allowed0. Coincident: both allowed
early, same positive marginals2/disallowed2, joint allowed2 and one
jointly allowed component. Therefore individual acceptance volumes do
not establish jointly accepted region. No probability assumptions.

Original C limits apply twice: original A canonical ≤1MiB surface,
256 revisions, ≤64 boundaries each axis, 3969 atomic rectangles,250k
atomic work, 16384 state entries,8MiB A/C report and original scalar
limits; C ≤256 allowed IDs,2048 refined cells,2M bound lookup work.
D outer strict UTF8/unique JSON keys,2MiB raw,8MiB output inclusive LF,
≤64 common cut boundaries each axis, ≤2048 common cells. Index-fill
common cover work ≤2×2048 valid assigned cells, fail at any overlap.
Exact Python integer area may exceed JS safe range, no JS parity claim.
Input malformed, source/receipt stale, bounds or dependency mismatch
refusal exit2 fixed stderr/no stdout. No truncated geometry.

Exact C source #84 head 52442f997713223c06b6f8737b26987e42e3f24f,
original remote ZIP SHA256 f3989d661f0764fff24c69d631322816518d7fa99a30b928372af27ee4881bb5
blob 2ab4c96bfd3f68b7dad427222f787f3f097cea8a.
C query_rectangle.py 8746B SHA256
71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d,
blob 1445babfad2718d197c992e8387ed22d6aaad96a; A surface.py 9269B SHA
1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315;
root bitemporal.py 5147B SHA
aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0.
Literal exact source lengths/hash preflight all three before actual C
same-buffer compilation; C and A existing loaders independently recheck
and activate exact literal source. No input-selected module/source or
package cache. Trusted entrypoint/interpreter/stdlib/OS required;
not sandboxing. Exact unchanged dependencies inside ZIP only.

Eight actual methods, 40 independent seeded dense small integer-grid
selectors (greatest effective then known) with 3×3 count, expanded
cell status, pair earliest witness and independent edge-component BFS
oracles; two exact counterexample CLI fixtures. No-selection/zero-area,
all acceptance, input permutation, duplicate/same IDs and stale digest,
actual 256/257 allowed IDs, 2MiB/+1 raw, 2025 refined cells pass and
2116 refuse upstream, extreme Gregorian exact area >2^53, three benign
modified dependency markers refused before activation. Representative
red before CLI existed (path strings sanitized). No inflated upstream
test credit. Fresh ZIP:

    sha256sum -c SHA256SUMS
    P=portable_lattice/l04/joint-query-rectangle
    for n in disjoint coincident; do python3 -I -B "$P/joint_rectangle.py" < "$P/example.$n.json" | cmp - "$P/example.$n.expected.json"; done
    (cd "$P" && python3 -B -m unittest -v test_joint.py)

Claim #1 comment 8255826910 observed main
0bcc074ff0f2324b7a62b0a78949816978a2679d, no full-repo suite,
main/host/native adoption, registry or deployment.
