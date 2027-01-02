# Pocket Lattice L08 — effective-version category crosswalk audit

Original offline Python 3.10+ implementation; standard library only. No inferred mapping, join, network, registry dispatch, execution of supplied data, or external dependency. This is independent of the AQ scholarly-format mapper.

```sh
python3 crosswalk.py < example.json
python3 -m unittest discover -v
sha256sum -c SHA256SUMS
```

API: `audit(spec: dict) -> dict` in `portable_lattice.l08.crosswalk`. Input object has exact keys:

- `source_vocab` and `target_vocab`: lists of unique scalar categories, with type identity retained. Bool, integer, finite binary64 real, string only. In particular `true`, `1`, `1.0`, and `"1"` differ. Positive and negative real zero denote equal real values. No null, list/object, Unicode surrogate, or nonfinite category.
- `selected_version`: explicit nonblank case-sensitive version label (not an inferred time).
- `cardinality`: `one_to_one` or `many_to_one`. Both require no source to point at multiple distinct targets; the former also rejects several sources pointing at the same target.
- `edges`: each exact object has `source`, `target`, and `version`. Order has no effect. Identity, aliases, near matches, and missing categories never imply edges.

The `selected` receipt reports missing source categories, uncovered targets, duplicate edge multiplicity, unknown categories, conflicting source targets, inverse-cardinality violations, and counts. Unknown edges are explicitly reported but contribute no coverage. `valid` requires a present selected version, complete declared source and target coverage and no selected issues. A missing selected version remains explicit rather than falling back. Other versions have independent audits and cannot silently alter the selected verdict. Version differences compare target sets only where the same source has valid vocabulary edges in both versions; missing sources and invalid/unknown edges appear in the separate version receipts. No time order is inferred from version labels. The tool reports ambiguity, not a chosen mapping. Output lists use deterministic typed value ordering, with version labels sorted lexically.

Bounds: 1,000 categories per vocabulary, 10,000 edges, 32 version labels including selected, 512 UTF-8 bytes per category string/version label, 2,048-bit integer limit. CLI reads at most 2 MiB plus one byte; strict UTF-8, duplicate JSON property refusal and finite numeric parsing. Schema/bound violations raise ValueError and CLI emits an error JSON with exit 2. Completed audits exit 0 even for invalid contracts; inspect `valid`. Inputs/outputs contain scalar categories and should be treated as untrusted data, not sanitized publication material.

The example is synthetic and intentionally includes invalid selected mapping plus a historical revision. Source ZIP contains complete portable source, tests, example and expected receipt, verification metadata and file checksums. Extract anywhere and rerun the commands above.

