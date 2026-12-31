# L02-B · Exact reversible typed multiset delta replay

Original offline fixed extension to reviewed L02 keyed multiset comparison. Given original snapshot, literal ordered key fields, and complete L02 report, reconstruct target multiset only if every supplied report field is regenerated exactly. Inverse reconstruction then proves the original multiset. No join, row pairing, inference of identities or preservation of physical/original row order; no registry, dependency installs, provider access, network, arbitrary code or deployment.

From standalone source ZIP root (Python 3.10+ standard library):

```sh
python3 -B -m portable_lattice.l02.replay.replay_delta < portable_lattice/l02/replay/example.json
python3 -B -m unittest -v portable_lattice.l02.replay.test_replay_delta
```

API `replay_delta.replay(before,key_fields,report)`. Strict JSON envelope exactly those fields. Original snapshot and target obey exact pinned L02 limits: ≤1000 rows each; combined canonical bytes ≤1 MiB; ≤128 fields, scalar records, 1–8 unique literal nonnull business key fields. Report ≤4 MiB canonical UTF-8, ≤2,000 groups, bounded residual counts/changes; transport ≤4 MiB and CLI output ≤4 MiB. Missing/null keys, nested/nonfinite scalar, duplicate JSON property, malformed shape, oversized counts, repeated group or residual entries, row key mismatch, invalid presence flag or unsupported types cause refusal. Invalid input exits 2 with fixed sanitized JSON stderr and no partial stdout; API raises ValueError.

Algorithm: validate original using pinned L02 indexing. Validate report's exact envelope, key spec, schema, nonnegative integer counts (booleans/floats never accepted as counts), each group/status, residual group key, unique residual rows and multiplicities, change-presence/value schema, and bounded canonical bytes before expansion. Subtract before-residual multiset and add after-residual multiset via canonical row tokens; refuse over-subtraction and expansion beyond bounds. No ambiguous duplicate row pairing is performed. Compare original versus candidate under pinned original L02 compare and require **canonical UTF-8 JSON byte equality** against entire supplied report, including exact group/changes order, all statuses, keys, values, field presence and counts. Python bool/int structural equality is not used. Reconstruct inverse separately by swapping residuals, validate its canonical multiset equals original and reverse report equals freshly computed target→original report.

Canonical serialization is pinned L02 compact sorted-key literal-Unicode JSON, typed booleans/integer/binary64-real/text distinct, signed zero distinct, no Unicode normalization, absent field vs explicit null preserved. Float token lexemes that parse to same finite binary64 value are equivalent; exact decimal text should be passed as strings. Reports that differ only in whitespace or object property ordering canonicalize identically; list/group ordering and numeric type remain exact.

Returned target and inverse arrays are lexically sorted by canonical row-token text, not by original row order, and contain every occurrence. SHA-256 fingerprints bind canonical original and target multiset arrays and forward/reverse canonical reports. Exact request bytes hashed separately by CLI. No origin authentication: a different internally consistent report can legitimately describe a different target; this is replay and invariant verification, not cryptographic provenance or authority. Synthetic data only.

Pinned original source ZIP SHA e1660b779ab7253c8c3e963bf506ebb42c616d54e5c8207c1f41e20f36445d38 and source file SHA b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347; standalone ZIP includes unchanged original source for replay, repository change confined to new replay/ files. Main b5a2ec877391b710e84a3487b6f91e3673b2d107, #85 exact parent 80b0088c35e513afe954e67d6128166978a4cbab, claim 8244606331.
