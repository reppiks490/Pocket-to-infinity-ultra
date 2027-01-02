# L07-B — fixed-child parent snapshot impact audit

Independent Python 3.10+ standard library utility composing exact reviewed L07 twice against the **same ordered child table and same typed key specification**. No joining, inferring child identity across snapshots, repairs, cascades, live data, deletion, network or registry operations. This is a diagnostic impact of supplied parent snapshots only, not proof of deletion, source completeness or real-world migration effects.

From clean ZIP root:
```sh
python3 -m portable_lattice.l07.impact.impact_audit < portable_lattice/l07/impact/example.json
python3 -m unittest portable_lattice.l07.impact.test_impact -v
sha256sum -c portable_lattice/l07/impact/SHA256SUMS
```

API `audit(spec: dict)->dict` with exact keys `parents_before`, `parents_after`, `children`, `parent_keys`, `child_keys`. Three arrays of bounded flat scalar objects, ordered explicit key arrays each 1–16 distinct nonblank fields of matching arity (validation by pinned L07). Before and after use the exact same child object list. Pinned L07 retains portable typed key identity (boolean true vs integer 1 vs real 1.0 vs string "1"; distinct positive/negative real zero, null distinct from absent). Exact scalar payload and keys validated even if non-key. No coercion.

Two original L07 receipts retained with their hashes, plus original input array/key fingerprints. Statuses: valid, ambiguous (duplicate target key), orphan (no target key), absent (missing one or more child key positions, takes precedence over null), null (explicit null key field). Matrix rows are prior state and columns after state; each cell counts exact child indices, with `indices` containing ordered zero-based index witnesses for every pair, and `changed_indices` for non-diagonal statuses. Both row and column marginals checked against independent L07 receipts, totals against full fixed child list. Parent reordering can change parent index evidence but must not itself change child status. Same valid status does not imply same parent payload; this report is not record lineage or a repair plan.

Bounds: 10,000 rows per array, 64 fields per row, 256 code points per key field, 4,096 code points per text value, safe integer magnitude ≤2^53−1 and finite binary64; no Unicode surrogates or nested values. ≤4 MiB canonical ASCII JSON budget and ≤4 MiB CLI input plus one sentinel byte; strict UTF-8 and duplicate JSON field refusal. Invalid API input raises ValueError, bad CLI input deterministic error JSON/exit 2, completed audits exit 0. Hashes use compact sorted-key ASCII JSON without final newline and demonstrate integrity of supplied data, not authenticity. Runtime verifies reviewed dependency SHA before import.

Fixture tests valid → orphan/ambiguous, orphan/ambiguous → valid, unchanged absent/null; additional tests explicitly distinguish integer, boolean, signed-zero and parent reorder. ZIP contains exact unchanged original parent module for standalone extraction and new extension. Publish only new `portable_lattice/l07/impact/` paths to avoid overwriting parent.

