# Saffron S09 — bounded compact coverage receipt adapter

Serialize an already supplied S06 civil-date coverage receipt as compact UTF-8 JSON, preserving the exact typed data, all Unicode IDs, ordered segments, and declared source-input digest label. This specific schema is checked before reserialization: exact fields/types, canonical ID ordering, at most 64 distinct IDs globally, a single contiguous active interval per ID, contiguous positive date intervals, summary counts, source digest shape. It does not change the caller's schema, raise S08/S09 limits, infer missing data, or authenticate the digest. Byte representation/hash intentionally changes; original semantic receipt remains equal.

```sh
python3 compact_coverage.py < example-input.json > example-output.json
python3 -m unittest -v test_compactor.py
```

Input at most 1,048,576 bytes, compact output at most 262,144 bytes. Oversized compact result or malformed receipt returns exit 2 with empty stdout; no silent truncation. Only this verified schema, not a general JSON normalizer or spreadsheet importer. Use compact output as S08 coverage CSV input. A Unicode-heavy source can still fail both formats; this is an explicit bounded path, not a universal conversion.

Python 3.12.16: twelve CLI subprocess tests (two topology regressions reproduced against the former source), Unicode-preserving roundtrip and expansion-fit/oversize cases, boolean-count refusal, extra field, wrong duration, duplicate key, malformed digest, global 64-ID boundary and reappearing-ID refusal. Sample actual #389 receipt. No native Pocket invocation or file registry changes.
