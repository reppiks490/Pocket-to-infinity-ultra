# E08 — qualified sequence-head to declared lineage evidence

Fixed offline L05-B continuity + independent L05 snapshot audits (through pinned continuity), then L17 declared graph integrity and L17-B reachability. Uses only synthetic explicit declarations, no actual invalidation, mutation, dispatch, provider access, execution plan, registry activity or truth/completeness claim. Four reviewed source modules copied exactly from two remote-readback ZIPs and checked before import.

From clean ZIP root:
```sh
python3 -m portable_lattice.l05.e08.pipeline < portable_lattice/l05/e08/example.json
python3 -m unittest portable_lattice.l05.e08.test_pipeline -v
sha256sum -c portable_lattice/l05/e08/SHA256SUMS
```

API `audit(spec:dict)->dict` in `portable_lattice.l05.e08.pipeline`. Exact keys `before`, `after`, `before_windows`, `after_windows` (L05 observations and inclusive explicit sequence windows), `mapping` (exact objects entity_id and dataset_id), `datasets` and `steps` (explicit L17 graph). L05 fields: entity_id, sequence, revision_id, payload_sha256. Window entity_id, start, end. Require same nonempty declared entity set, same start per entity, and after end >= before end. Pinned L05 separately validates both windows, and L05-B compares distinct observations. Refuse any gaps in either window, conflicting claims/revision reuse, missing prior distinct observations, truncated or changed declared scope, outside-window observations and new variants at prior coordinate. Identical receipt duplicates allowed with original L05-B counts; no continuity/completeness inferred beyond supplied windows.

Explicit one-to-one mapping must cover exactly all declared entities, distinct dataset IDs, graph may contain other downstream/unrelated nodes. Require valid L17 graph and each mapped dataset's declared SHA equals that entity's exact **before window-end** payload digest. Select unique exact before/after head coordinates (identical duplicates collapse only for head comparison). If after head digest changes, construct exact L17-B change claim using mapped dataset and before/after SHA; if digest identical classify unchanged even after sequence extension or reversion. Head-only comparison does not assert unchanged intermediate observations. All gates precede L17-B reachability. In all-unchanged result impact is null and traversal not called. If changed, actual L17-B yields downstream typed witnesses over declared graph only. No selected source truth, actual downstream change, or production action implied.

Retain full continuity and graph receipts, heads, explicit change claims and impact if run; SHA-256 compact sorted-key ASCII JSON without final newline for each stage, request and pinned dependencies. Exact before/after identities and duplicate accounting remain in continuity. Bounds: ≤10,000 event receipts per snapshot, 1–32 declared entities/mappings, L17-B graph ≤512 datasets and steps each, 256 references/role, ≤4,096 edges, parent caps; ≤4 MiB request and ≤32 MiB result. Strict UTF-8 JSON, integer sequence, duplicate fields and noninteger values refused. API raises ValueError on invalid/ unqualified inputs; CLI deterministic JSON error exit 2, completed report exit 0. This is synthetic evidence, not execution assurance.

Tests use actual pinned modules, independent typed reachability oracle, mocks confirming early refusal and no impact on unchanged payloads, maximum sequence coordinate, duplicate counts and CLI. ZIP includes four exact reviewed sources for standalone extraction. Publish only portable_lattice/l05/e08 new subtree; do not rewrite original modules.

