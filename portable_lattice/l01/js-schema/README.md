# L01-J independent pure JS observed schema drift
Fixed strict JSON text {before,after} with flat scalar rows. Classify integer and real by exact lexical token before conversion, keep 1.0/1e0/-0.0 real and -0 integer, refuse unsafe integer/nonfinite real/invalid Unicode/malformed UTF8/duplicate keys and nonscalar values. Finite real lexemes may underflow to zero without category change; no real numeric value emitted, universal cross-runtime floating conversion boundary claim not made. No row values returned (field names exposed by design). Independent exact counts/absence/null/type presence, observed required flag, empty-denominator unavailable, integer cross-multiplication signs, Unicode codepoint field order. Raw 1 MiB cap; 1000 records each, 128 total distinct fields, 128 UTF8 bytes field names and 4096 UTF8 bytes string values. Malformed nesting limited to depth 16, supported flat records unaffected. No inferred schema contract/migration, source authenticity/privacy/completeness, provider, browser/device or live claim; synthetic only.
Root #72 17820e8aa380c09ec08cef4f5bb5e771b300ce83 schema_drift.py blob 637cd53be2955e5653a6d3f0901ca27e882a9da5 SHA ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9. Claim #1 8249943066.
From extracted root:
```
node portable_lattice/l01/js-schema/cli.mjs < portable_lattice/l01/js-schema/example.json
PYTHONDONTWRITEBYTECODE=1 python -B portable_lattice/l01/js-schema/test_schema.py
```
Six methods, 131 actual paired valid CLI cases (110 seeded, 8 boundaries, 11 numeric lexical cases incl 25000-character finite mantissa, sample, exact 1MiB cap), independent Fraction rate sign/kind oracle. 16 paired invalid cases plus above-cap both refuse, exact fixture and no-value witness.
