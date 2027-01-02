# L20-V3-B: typed crosswalk-qualified divergent snapshot merge preview

Static offline candidate, fixed slice B. Actually invokes the original L08 selected-version
crosswalk audit separately on base/left/right, an explicit typed projection, L07 foreign-key
audit on all projected snapshots, and new L02-V3-A conservative three-way merge preview with
its forward/inverse exact replay helpers. L07 audits any proposed merged rows again.
No arbitrary dispatch, registry, external writes, real data, deployment, or production claim.

Use:
  python3 -I -B portable_lattice/l20/compositional-acceptance-v1/slice-b/slice_b.py < portable_lattice/l20/compositional-acceptance-v1/slice-b/example.json

Input: exact five keys crosswalks, parents, base, left, right (crosswalks exactly
base/left/right). Each crosswalk has the original L08 schema, selected version explicitly stated
and identical across all snapshots, one-to-one mapping, all selected mappings exactly identical
in typed source and target values. Historical version edges may differ and remain audited but
are not selected; changed selected version or selected mapping refuses. Each row flat JSON with
non-null id and category, arbitrary bounded portable scalar payload. Parent rows are exactly
one category key and must completely and uniquely cover the target vocabulary (even if no
children). Strict UTF-8 JSON, duplicate keys reject. Category signed negative zero rejects:
L08 collapses the distinction that L07/L02 preserve. Other typed scalar values are preserved.
Integer range ±(2^53−1). Row bound 1000 per side, 64 fields, 128-byte names, 512-byte category
strings, 4096-byte payload strings; raw 512 KiB; output 4 MiB and inherited L02 bounds.

Three-way output is a preview, not a merge action; divergent changes on the same typed id group
withhold *all* merged rows and proposed merge receipts, even when independent groups could merge.
Duplicate occurrence counts preserved, no duplicate pairing, field-level merge, row order,
chronology, source authenticity, privacy or external mutation claim. L02 producer and inverse
replay receipts are independently checked for group count, selected/side digests and full
merged multiset equality against a separate local Counter oracle. Parent pointers checked
against actual typed targets; projection retains all other values and row counts.

Outcome for exact fixture: four distinct typed categories 1, true, "1", 1.0 mapped into four
target text labels, two left-only and two right-only group changes, five merged rows including
duplicate c, no conflict. Refusal tests dependency tamper, changed mapping, ambiguous map, missing/duplicate
parent, unknown source, signed-zero category, duplicate JSON, row cap. Conflict tests include
divergent edit and delete/modify; same change, empty snapshots, prior scope test. Initial test
run captured before implementation (script absent); final suite 15 tests, one CLI fixture.
An order-only test assertion was corrected to compare the documented unordered multiset by
id; it was not a production defect or additional method. Source exact bytes verified before
imports; SOURCE_PINS records immutable archive identities. The literal three-way source path
is fixed in code, not input-selected; no runtime registry or arbitrary dispatch.

Slice A separately published at #150 13d247a8d58dbd1e09e4e170fabd7dd36b1cf2f9,
archive SHA a1e7309d42d8beb690c755686726a80534b0ecbc96e1bdeb631267b23cea4e78,
six tool families previously invoked. It is referenced, NOT rerun; only three families
executed in this pack (L08 L07 L02). Do not credit nine jointly verified families before
a separate joined acceptance record. No production readiness inferred.
