# L02-V3-C — bounded conflict consequence feasibility

Given exact base/left/right typed scalar snapshots and the original V3-A
conservative conflict receipt, evaluate explicit additive constraints across
all hypothetical whole typed-key group decisions (base/left/right). Fixed
nonconflict groups preserved. No actual decision, recommended choice, field
merge, duplicate pairing, inference, mutation or row order claim. Counts are
choice combinations, not a deduplicated number of datasets. No row values
echoed; field names and hashes may be sensitive, synthetic data only.

Exact input keys base,left,right,key_fields (original A contract),
snapshot_sha256 map with exact base/left/right canonical sorted row multiset
digests (duplicates retained), receipt_sha256 digest of full freshly
recomputed exact A receipt, constraints (1..8 distinct objects). Canonical
JSON original L02 sorted keys compact UTF-8 ensure_ascii=False; no trailing
LF. Digest binding relative to supplied declarations only, not authenticity.

Constraint objects exactly:
- {metric:"row_count",min,max}
- {metric:"field_present",field,min,max}
- {metric:"field_nonnull",field,min,max}
- {metric:"field_type_count",field,kind,min,max}
Limits are inclusive exact nonnegative integers ≤300, min≤max. Kind one of
null,boolean,integer,real,string (literal scalar typing). Presence includes
explicit null; nonnull excludes absent and null; type count requires actual
field presence. Absent field contributes zero, no inferred defaults.

Actual A recomputed before any use of supplied receipts. Exact typed group
receipt counts/side digests and exact selected nonconflict counts/digests
matched against indexed source rows. Compute fixed additive contributions
and per-conflicted whole-group side vectors, enumerate all 3^n combinations
(n≤8), report extrema, per-constraint counts, joint satisfying/nonsatisfying
counts, each individually possible but jointly impossible discriminator.
If no satisfying combination, no B proof or witness; if feasible, one
deterministic lexically ordered hypothetical witness (base/left/right enumeration)
goes through actual reviewed B resolution-preview and exact inverse replays
from all three snapshots. Verify complete merged multiset and measured
constraint values against independently reconstructed selected groups. Report
only digest/count and proof metadata, not raw merged rows. Witness is merely a
constructive feasibility certificate, never a selected or applied resolution.
No conflict has one fixed choice combination (even empty snapshots).

Bounded input: raw JSON ≤512KiB inclusive; 300 total rows across snapshots,
256KiB total canonical row bytes; 8 conflicting groups (6561 combinations),
8 constraints, inherited A/B scalar/field/source limits; output canonical JSON
≤1MiB. These conservative caps ensure hypothetical witness replay remains
bounded. Strict duplicate JSON keys, UTF8, nonfinite values checked. Stale
receipt/snapshot, malformed criteria, source cap or invalid producer refusal
exit2 sanitized JSON stderr and no output. Feasibility diagnostics exit0;
infeasible is not a successful merge.

All four literal immutable reviewed source bytes preflight exact length and
SHA before activation; B root compiled from those held bytes. B's existing
reviewed loader independently checks exact original three source bytes and
compiles those bytes with inert namespace bindings, not package search or
cached bytecode. No input-selected path or code, no arbitrary dispatch.
Recommend fresh isolated CLI -I -B; not hostile interpreter/stdlib sandbox.

Claim #1 8253807272; #85 parent
836c107901ce4b76832759de31b374019261b88b, observed main
9bfa15b5c3aabdf958b511450f5e258c3fde8f4c. SOURCE_PINS.json exact Git blobs,
bytes/SHA and immutable commit. Untouched originals embedded only, no loose
dependency overwrite. 15 actual new methods, 30 seeded independent full
row-multiset enumeration oracle cases, 2 exact CLI fixtures (feasible and
individually attainable but jointly impossible), standalone B receipt
comparison for a satisfying witness, bool/int/real/text/signed zero,
duplicate and Unicode null/absence controls, stale/tamper, cap and cap+1 for
512KiB raw and 256KiB row bytes, 300 rows, 8/9 conflict groups, 6561 exact
combination boundary. Test-first missing CLI red observed. No extra credit
for repeated original invocations or generated combinations.

From fresh ZIP extraction root:
  sha256sum -c portable_lattice/l02/conflict-feasibility/SHA256SUMS
  python3 -B portable_lattice/l02/conflict-feasibility/test_feasibility.py
  python3 -I -B portable_lattice/l02/conflict-feasibility/conflict_feasibility.py < portable_lattice/l02/conflict-feasibility/example.json | cmp - portable_lattice/l02/conflict-feasibility/example.expected.json
  python3 -I -B portable_lattice/l02/conflict-feasibility/conflict_feasibility.py < portable_lattice/l02/conflict-feasibility/example.impossible.json | cmp - portable_lattice/l02/conflict-feasibility/example.impossible.expected.json
No native/registry/external action, actual resolution, production or deploy.
