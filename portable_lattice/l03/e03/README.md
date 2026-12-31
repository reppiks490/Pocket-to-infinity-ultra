# E03 / L03-A · As-of temporal coverage evidence workflow

Original fixed offline composition of exact L04 bitemporal retrieval → L03 UTC point-grid observation evidence, plus separate L09 caller-declared integer interval ledger → L19 validated accessible coverage report. No model, provider, acquisition, dynamic dispatch, registry, path inputs, network, deployment or arbitrary execution.

From source ZIP root (tested Python 3.12, standard library; L19 needs Python 3.10+):

```sh
python3 -B -m portable_lattice.l03.e03.temporal_coverage < portable_lattice/l03/e03/example.json
python3 -B -m unittest -v portable_lattice.l03.e03.test_temporal_coverage
```

Request exactly fields revisions, effective_at, known_at, grid, interval_window, intervals. Revisions carry L04 entity_id, revision_id, effective_at, recorded_at, payload flat scalars. grid exactly start/end/step_seconds for L03 UTC half-open expected point window. interval_window is [start,end] integer endpoints, intervals are objects with id/start/end; these are independent caller-specified units, **not UTC timestamps or inferred duration from grid points**. All four original validation contracts apply. 2 MiB UTF-8 CLI input, 32 MiB serialized output, duplicate keys and nonfinite inputs fail closed with fixed JSON stderr, exit 2 and no partial stdout. Successful CLI emits JSON + LF; contains exact request SHA-256.

Only each entity's latest eligible effective/recorded winning revision contributes its effective timestamp. Later-known corrections receive no retrospective credit, even if effective during the grid window. Distinct entities at same timestamp preserve multiplicity. L03 distinguishes exact aligned, duplicate, off-grid and outside/at-exclusive-boundary points; a point is not an interval. L09 calculates caller-supplied overlap/gap spans independently. L19 revalidates both receipts and renders static escaped HTML with semantic tables and textual statuses plus text equivalent. No source completeness, actual calendar/feed truth or interval coverage inference from point selections.

The result includes projected selected identities (payload intentionally omitted), all selection audit counts, full L03/L09/L19 receipts, scope and conservation checks. Each fixed stage hash binds input and output as ASCII JSON (sorted keys, no optional whitespace, escaped non-ASCII, no LF, Python scalar spelling); L04 output hash covers full selected records including payload, with separate projection digest for emitted selection. The request SHA binds original transport bytes separately. Hashes attest claimed receipt contents, not independent source truth. Audit counts expose excluded batch volume; do not use them as point-in-time model inputs.

Synthetic fixture: two winners at grid start, one off-grid, one exactly at excluded end, one future-known new observation and one later correction excluded. Expected 3 points, one observed, two missing, one duplicate, one off-grid, one outside; subsequent known cutoff sees additional points without changing independent overlap/gap duration (2 overlap, 2 gap). No row case reports missing points rather than inventing completeness.

Original L20 ZIP SHA 795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f. Exact original four component Python files vendored unchanged, per-file pins in root MANIFEST.json. Assessed repository main daefae5d82e2f06337748607a132e0c2f0482b16, claim 8244085350; no source modifications to prior component paths or L20 release are represented by this composition.
