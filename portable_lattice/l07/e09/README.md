# E09 / L07-C · fixed two-stage categorical crosswalk → unchanged-child foreign-key impact

A bounded standard-library offline integration of two reviewed exact selected-version crosswalks (L08-B, with its original L08 dependency) and parent snapshot impact (L07-B, with its original L07 dependency). It distinguishes typed categories throughout, verifies each selected path independently, creates a fresh projected child list without changing source records, then compares two parent snapshots against that **identical** projected child list. It does not materialize a parent join, infer matches, execute a cascade, mutate a source table, infer entity identity, or establish source completeness.

## Input and execution

From the SHA-verified source ZIP's clean extraction root:

```sh
sha256sum -c portable_lattice/l07/e09/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l07.e09.test_crosswalk_impact
python3 -B -m portable_lattice.l07.e09.crosswalk_impact < portable_lattice/l07/e09/example.json
python3 -B -m portable_lattice.l07.e09.crosswalk_impact < portable_lattice/l07/e09/example.json | cmp - portable_lattice/l07/e09/example.expected.json
```

API: `report(spec)` with exactly these keys:

- `a_to_b`, `b_to_c`: each reviewed L08-B stage schema, with explicit nonempty source/target vocabularies, `selected_version`, cardinality and versioned edges. Both selected audits must be valid. The exact typed middle vocabularies must agree; no selected version or missing-edge inference. Other historical versions may be separately invalid under L08-B semantics, but all their scalar values still obey this integration's supported domain.
- `children`: ordered bounded flat source rows. `source_field` names the explicit A category, which must be present, non-null and mapped in the selected composition. `target_field` names a distinct nonblank field that must **not** already exist in any child, even with null; it is added only to a fresh internal projection.
- `parents_before`, `parents_after`: two bounded flat parent snapshots with the explicit single `target_field` category present, non-null and in the declared C vocabulary. Empty snapshots and duplicate categories are supported; out-of-vocabulary parent rows are refused. Parent payloads are not joined into children.
- `source_field`, `target_field`: distinct explicit nonblank field names. Non-key payload values may be ordinary flat JSON scalars including null; category null/missing is never substituted or silently dropped.

Shared-domain boundary is intentionally strict: typed boolean, integer, nonzero finite binary64 real, string. Both signs of binary64 real zero are refused anywhere in category vocabularies/edges or record values because reviewed L08 composition normalizes real signed zero, while reviewed L07 key identity preserves exact float.hex. Integer zero is supported; integers outside ±(2^53−1), nonfinite values, nested payloads, invalid Unicode and duplicate JSON keys are refused. String categories: max 512 UTF-8 bytes. Row field names max 256 Unicode code points, payload strings max 4096 code points, 1000 rows per snapshot/list, 64 fields per parent and 63 per original child, 256 categories per vocab, 2048 edges per stage. Raw and canonical input ≤1 MiB; projected child canonical bytes ≤2 MiB; impact input ≤4 MiB; output ≤2 MiB. These are narrower than some independent reviewed tools. No approximation, type coercion or silent truncation. API canonical budgets are checked incrementally after shape/domain validation; CLI refuses oversize input before parsing.

## Gate and receipts

Four literal reviewed dependency source hashes/byte lengths are checked before imports. The fixed L08-B compose is executed first, then selected-edge paths are independently reconstituted using explicit typed keys and compared against every returned witness and final mapping. The fresh internal projection adds exactly one selected target to each unchanged source row. Full original input hash is checked again after both stages. Only after valid stage, row, path and projection checks does the fixed L07-B impact run; the same projected child list is used for both parent snapshots. A separate typed parent-multiplicity oracle verifies every child status, the complete transition matrix, witness indices, parent/child count partitions, impact input digests, and change conservation. No absent/null child states are fabricated; those rows were rejected before impact, so the matrix retains zero cells for these classifications.

Outputs include typed per-child witness labels and SHA-256 commitment to each actual selected path, selected-path hashes, exact status transition indices/counts, parent partition counts, and stage input/output hashes. They do not echo raw category or payload values, input field names, version labels or projected rows. Hashes are integrity witnesses, **not anonymity** (low-entropy categories can be guessed); only synthetic or authorized non-sensitive input should be used and no confidential row hashes should be publicly published. The bounded result makes no real-world source coverage claim.

The fixture deliberately differentiates boolean true, integer 1, real 1.0 and string "1" through 5→4→4 categories. Five child rows all change states: valid→orphan 1, ambiguous→valid 1, valid→ambiguous 1, orphan→valid 2. There is no parent payload join. Sixteen unittest methods cover normal and invalid paths, independently enumerated 81 small two-child parent count state combinations inside one method, 24 shared-domain refusal subcases inside one method, input byte bounds, malformed transport, injected composition/impact corruption, source mutation and actual CLI output. Counts are methods, not subcases inflated into tests.

Base a95d82db1019157b0c17f49c13caba6b03be8b21, prior L07-B PR #123 head fb95d31feb5728915485d4c110a335bae2a2c64e, L08-B PR #122 head 7696e96502d74af044141b00bf8b0e1b5f140a71, claim issue #1 comment 8245204470. Manifest records the exact original source ZIPs and immutable Git blob references. Only these new E09 paths and exact dependency copies in the standalone ZIP; no original source modification or deployment.
