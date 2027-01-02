# L11-B — fixed-config group partition stability audit

Standalone Python 3.10+ standard-library wrapper for exact reviewed L11 group split, fixed two-snapshot synthetic input, distinct from initial cohort split. No training, split optimization, population independence, identity authentication, live data or registry activity.

From extracted ZIP root:
```sh
python3 -m portable_lattice.l11.stability.stability_audit < portable_lattice/l11/stability/example.json
python3 -m unittest portable_lattice.l11.stability.test_stability -v
sha256sum -c portable_lattice/l11/stability/SHA256SUMS
```

API `audit(spec: dict)` in `portable_lattice.l11.stability.stability_audit`. Exact request keys `before`, `after` (each list of exact `{"record_id":"synthetic-id","group_id":"synthetic-group"}` objects), `salt` (nonblank exact string), and `partitions` (list of exact `{"partition":"label","weight":1}` objects). A single explicit config applies to both snapshots. There is no alternate salt, tuning or target quotas.

Independently invoke pinned L11 twice and require matching config digest. Retain original full manifests and canonical hashes. Compare identical exact record IDs: stable membership (same group and partition), moved group but same partition, moved group and changed partition, or same-group changed partition (unexpected under fixed config; explicitly flagged). Added/removed IDs are separate and no matching is inferred across different IDs. Shared groups record before/after member counts, group hash/partition stability; added and removed group IDs are separate. Row reorder and changes to group membership count do not affect a fixed group's assignment. Group moves reflect declared IDs only, not authenticated real identity or motive. Per-partition original counts retained and independently checked against sorted assigned record and group IDs; digest each sorted ID array using compact sorted-key ASCII JSON (no newline). Stable group assignment is based on exact group hash and partition, not input row order; status false for any same-group assignment anomaly. Check record/group category conservation and full per-partition count conservation. Empty snapshots produce explicit zero counts for configured partitions.

Bounds: ≤10,000 rows per snapshot, ≤32 partitions, weight integer 1..1,000,000 (booleans refused), labels/IDs/salt ≤256 code points, nonblank, no Unicode surrogates, ≤4 MiB canonical total request and CLI limit. Exact UTF-8 JSON with duplicate fields, floats, nonfinite, unknown fields refused. CLI deterministic JSON, exit 2 on invalid request; API ValueError. Hashes do not prove source or person authenticity. No assertion of group or sample independence.

Synthetic fixture distinguishes same-partition and cross-partition group movement; tests include independent direct SHA-256 group-domain/threshold oracle over 200 group witnesses (150 distinct labels), empty and bounded inputs, reorder, additions/removals, per-partition counts/digests, and actual CLI. Original parent source hash is verified before import. ZIP contains unchanged original parent module; publish only new `portable_lattice/l11/stability/` subtree to avoid overwriting parent.

