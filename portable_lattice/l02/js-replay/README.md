# L02-F integer-domain exact multiset replay (ES module)

Independent pure ES module, async Web Crypto SHA-256, fixed Node stdin CLI. Takes the original Python L02-B producer's exact report, before rows, and ordered key fields. Reconstructs target from exact residual counts, independently re-derives the entire producer report and compares it, reconstructs inverse and re-derives the inverse report. Typed booleans, safe integers, strings and null payloads; missing and explicit null distinct; keys nonnull. No row order claim, no authenticity, source completeness, entity pairing, database mutation or deployment. Duplicate groups never paired.

**Restricted portable domain:** transport refuses every decimal/exponent numeric lexeme, including 1.0; these are valid original Python real types but JS Number loses their lexical type. API accepts only plain JSON values with safe integer numeric values; callers must not pass parsed real values that have lost original lexical type. UTF-8 strict duplicate-key parser, Unicode codepoint order, flat records, 1000 rows per snapshot, 128 fields, 8 unique key fields, 128-byte field names, 4096-byte text, 1 MiB combined canonical row budget, 4 MiB raw request/output. Source values are emitted as required by replay; use synthetic or authorized non-sensitive data only. Never treat hashes as anonymity. Browser-compatible ES APIs are used; actual browser execution is not claimed.

From verified clean ZIP extraction:
```sh
sha256sum -c portable_lattice/l02/js-replay/SHA256SUMS
node --test portable_lattice/l02/js-replay/test_replay.mjs
node portable_lattice/l02/js-replay/cli.mjs < portable_lattice/l02/js-replay/example.json | cmp - portable_lattice/l02/js-replay/example.expected.json
python3 -I -B portable_lattice/l02/js-replay/parity.py | cmp - portable_lattice/l02/js-replay/parity.expected.json
```

Actual 5 Node methods, 133 positive exact full CLI comparisons with reviewed Python producer/replay (128 generated, 5 fixed), 9 JS refusal inputs including unsupported real lexemes and tampered reports. Literal Python CLI example byte parity. Two Python dependencies pinned to exact L02-B ZIP and independently matched both PR85 commit blob identities. No installation or network required. Claim #1 comment 8247233438; main d83b2d5cfa0290192e9f01f77d5820ea4816b1af; original reviewed ace6e820288b0a6e919a92d52d0d713704f94647; PR85 head 733a45a05a885d1222b99a6842fd43c714a25e53.
