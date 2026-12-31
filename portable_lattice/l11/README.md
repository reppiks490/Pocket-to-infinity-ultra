# Pocket Lattice L11 · Reproducible group-locked partition manifest

Deterministic offline partition assignment to immutable group identifiers; each group is assigned once and every matching record follows it. Uses synthetic identifiers only and no model, training, statistics, registry, network or external data. This is a manifest, not evidence that groups are independent, equal-sized, unbiased, adequately sampled or balanced. Real leakage can arise through unknown relationships between distinct group IDs; the audit cannot establish their absence.

## Run

Python 3.9+ standard library.

```sh
python3 group_split.py < example.json
python3 -m unittest -v
sha256sum -c SHA256SUMS
```

API `group_split.split(records,salt,partitions,assignments=None)`. Input envelope exactly `records`, `salt`, `partitions`, optionally `assignments`. Records are `{"record_id":"a","group_id":"synthetic-A"}`. IDs globally unique by exact literal value, grouping by literal group ID. Partition list objects `{"partition":"train","weight":3}`, distinct labels sorted lexically; weights are integers from 1 to 1,000,000, excluding booleans/floats. Max 32 labels, 10,000 records or proposed assignments, IDs/labels/salt max 256 Unicode code points, nonblank and no lone surrogates; CLI input ≤4 MiB UTF-8 with no duplicate keys. Explicit salt is **nonsecret**, retained in the report for reproducibility. Never pass credentials or personal data. Malformed input exits 2 with sanitized fixed JSON stderr and no partial stdout.

Given sorted partition labels and total integer weight W, encode the group identity as UTF-8 compact JSON array [salt,group_id], with domain prefix `pocket-lattice-l11-group-v1` followed by a zero byte. SHA-256 produces unsigned integer H. Assign bucket floor(H × W / 2^256) with exact integer arithmetic, selecting first cumulative weight greater than this bucket. This is weighted hash partitioning over a finite hash space, which may have minuscule discretization bias; no random seed library, floating thresholds, record ordering or model. No promise of exact count proportions. Group assignments remain stable when other groups are added or removed with unchanged salt and weights. Changing IDs, salt, label set or weights may change assignments.

Report has group digest, group ID, partition and record count per group; each record ID, its group and assigned partition; per-partition group and record totals. The algorithm version and nonsecret salt are explicit. Groups and assignment records are lexically sorted. Three SHA-256 fingerprints use respective prefixes `pocket-lattice-l11-records-v1`, `pocket-lattice-l11-config-v1`, `pocket-lattice-l11-assignments-v1` followed by zero byte, and UTF-8 compact JSON, keys sorted, literal Unicode: sorted records, salt and sorted partition config, sorted assignments respectively. Reordering input records or partition definitions leaves all hashes unchanged.

Optional proposed assignment rows must have exactly record_id,group_id,partition. Repeated record IDs and unknown partition labels are invalid. The separate audit lists missing/unknown IDs, group-label disagreement, leaked group IDs (computed from authoritative input grouping across known proposed IDs, not claimed grouping), and disagreement with deterministic assignment. `passes` means all five lists empty; missing or unknown IDs are not silently dropped. The audit never alters the generated assignment manifest.

Source base `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`, coordination claim 8243656270.
