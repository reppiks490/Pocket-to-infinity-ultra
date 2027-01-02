# L08-V4-E — literal row-bound count/map drift

Use the fixed CLI on caller-provided **synthetic flat row** snapshots; no actual population, identity, causation, remapping or data-source inference. It verifies that both exact L08-D count vectors represent each supplied occurrence. Same literal ordered source and target vocabularies, maps, versions and cardinality are required. Source vocab explicitly lists zero-count categories. False, 0, 0.0 and "0" remain distinct typed values. Negative real zero and oversized numeric lexical tokens refuse, consistent with D; existing native gateway limitations are unchanged.

Request keys: source_vocab, category_field, earlier_rows, later_rows, drift_request, drift_stdout_sha256. Each row is a JSON object with at most 64 scalar/null fields, snapshots at most 1000 rows, vocab 1–256 categories, each string at most 512 UTF-8 bytes, integer magnitude at most 2048 bits, finite float, strict duplicate-key/UTF-8 rejection, 8 MiB total wire cap. Every repeated row occurrence counts; no linking of identities. Absent, null and outside-vocab counts are separate. Any such occurrence withholds the entire drift; both drift request and pin must then be null. Malformed input refuses. Even empty fully covered snapshots require exact explicit-zero D counts.

For fully covered inputs supply actual D request and SHA-256 of its exact canonical stdout including final LF. D request contains two actual A requests with original A stdout pins. The wrapper independently reconstructs both typed count maps before invoking D, validates the literal common map, independently calculates all four cross-projections, exact signs, interaction and rational half-sums, then compares the entire D receipt byte-for-byte to the expected canonical result. A valid different D receipt is rejected even if endpoint changes are identical. Output contains anonymous aggregate summaries and target ordinals only. Canonical sorted-key ASCII row-array digests preserve sequence order; counts ignore order; digests are not privacy or entity identifiers. Withheld input does not activate D.

Fixed dependencies are checked in bounded same-byte buffers and staged in private temporary storage before fixed isolated interpreter invocations. Trusted entrypoint/interpreter/filesystem required; this is not a sandbox. No network, actual datasets, dynamic dispatch, registry or route changes. Original D/A/root bytes are unchanged and embedded for portable replay. No new credit for upstream tests.

From extracted root:
```
python -I -B portable_lattice/l08/row-bound-count-map-drift/test_rows.py
python -I -B portable_lattice/l08/row-bound-count-map-drift/row_bound_drift.py < portable_lattice/l08/row-bound-count-map-drift/endpoint.json
```
