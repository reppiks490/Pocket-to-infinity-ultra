# L03-B — multi-source exact UTC-grid observation overlap

Fixed offline multi-source extension of reviewed L03. No provider calls, source independence, source quality/completeness assertion, timing substitution, interval inference, or live activity. Python 3.10+ standard library only. Reviewed `grid_coverage.py` is included unchanged from exact L03 archive, verified against SHA-256 before import.

From clean extracted ZIP root:
```sh
python3 -m portable_lattice.l03.multi.multi_coverage < portable_lattice/l03/multi/example.json
python3 -m unittest portable_lattice.l03.multi.test_multi -v
sha256sum -c portable_lattice/l03/multi/SHA256SUMS
```

API `audit(spec:dict)->dict` from `portable_lattice.l03.multi.multi_coverage`. Exact request keys `start`, `end`, `step_seconds`, `sources`. UTC canonical timestamps, positive exact integer seconds, half-open [start,end), zero-length allowed. Each source exact object `{"source_id":"synthetic-id","observations":[...]}`; nonblank distinct string ID ≤128 UTF-8 bytes, at least one source, 16 max. Each source separately runs pinned L03 on the common grid. No per-source overriding grid, no bucket rounding or timestamp substitution. The exact L03 receipt per source includes observed points/counts, duplicate on-grid observations, off-grid and out-of-window observations and original gap ranges.

Across sources, count union exact observed grid points, common intersection observed by all declared source IDs, uncovered grid points observed by none, per-source exclusive observations (exactly that source), all-pair intersection counts and unique source multiplicity histogram including zero. Duplicate observations never inflate distinct-source multiplicity. Per-point sorted source membership is the exact witness for common, exclusive and pairwise results. All-source gap ranges use L03 on the union of exact observed timestamps, retaining clipped half-open endpoint semantics. Zero-length grid yields all counts zero, fractions null, gap list empty; supplied observations remain classified in source receipts. A single declared source can have common=union, not evidence of independence. Source ID is just a declared label and is not identity verification.

Bounds: ≤20,000 total observations, ≤10,000 expected buckets and L03 step bounds. CLI reads ≤1 MiB + one sentinel byte, rejects duplicate JSON keys, invalid UTF-8, noninteger numbers and malformed shape. API fails with ValueError for invalid input; completed CLI outputs exact deterministic JSON and exit 0; invalid input exit 2 with stable error JSON. Source order independent (sorted source IDs); timestamp observations form exact counted multisets. Source receipt SHA256 uses compact sorted-key ASCII JSON without terminal newline. Hash is integrity, not authenticity.

Test suite includes independent small integer-grid oracle (60 enumerated parameter/stream cases), boundary gaps, duplicate/ineligible observations, no coercion, actual CLI and deterministic receipts. Synthetic example tests both overlaps and complement. Source ZIP contains the exact original parent module and new subtree; publish only new `portable_lattice/l03/multi/` files to avoid overwriting existing source.

