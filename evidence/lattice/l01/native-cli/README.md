# Lattice L01-C · independent native schema CLI witness

The landed #198 native data wrapper is checked against the reviewed original L01 source and an independent schema-specific oracle. This is an evidence-only addition, not a modification of Pepe's source or a new native tool. Scope: exact #198 merge a95d82db1019157b0c17f49c13caba6b03be8b21 and original L01 #72 commit 3ef5a8c02434e301408dc170a199c031151f17fc. Claim issue #1 comment 8245154721.

## Read the complete sources before execution

All four exact native files were fetched as text at the merged immutable commit. Their complete contents were reviewed before any execution. The computed Git blob SHA-1 from each received byte sequence matched the GitHub-returned blob identity. SHA-256 of each import matched the wrapper's literal PINS. The native schema_drift.py bytes were independently matched against the reviewed original L01 module extracted from the SHA-verified original L20 archive and the exact L01 #72 Git blob. See SOURCE_REVIEW.md and MANIFEST.json. No unrelated source, dependencies or extension registration was loaded.

## Actual cases and results

- 128 deterministic schema-specific generated cases, and 16 fixed valid cases, checked through an actual isolated CLI subprocess. Original L01 independently decodes and compares, while the independent oracle decodes input separately and uses per-field projections and Python Fraction comparisons for absent/null rates. Canonical JSON encoding prevents bool/int/real equality coercion in semantic checks.
- Fixed cases cover empty before/after, both empty, nonempty snapshots with empty records, unequal denominators/rate equality, type turnover, typed zero/bool/real/string, Unicode field and value preservation, exact portable integer bounds, UTF-8 field/text limits, record/field bounds, row reordering and exactly 1,048,576 input bytes.
- 26 raw negative cases: duplicate row/envelope/escaped keys; nonfinite constants and overflow exponent; portable integer overflow; invalid UTF-8; escaped surrogate; nested object/array and unsupported snapshots; extra/missing keys and invalid JSON; 1,048,577 input bytes; record/field/union/UTF-8 limits; deep nested input. Original InputError and native generic refusal are both required; native output must be absent.

All 144 positives agreed semantically with both the original and independent exact oracle. All 26 invalid inputs were rejected by both; native exit 1 with no stdout and generic refusal. 170 distinct case identifiers and actual native CLI invocations in the recorded run, no new unittest methods. Actual repeated execution is tracked separately from unique case count. A positive original API result is compared semantically, not by native formatting or original CLI exit code. The proof is bounded to these reproducible synthetic cases; it does not prove arbitrary input equivalence, operational completeness, MCP server qualification, service registration, host access, deployment, or other native arithmetic/header operations.

## Reproduce

First recover the four exact native source files at the pinned commit from an authorized source, and exact original reviewed L01 schema_drift.py. Check MANIFEST.json for immutable paths, source SHA-256 and Git blob identity, inspect source and do not substitute other code. The verifier checks all four pins and original source bytes before executing **only** the literal native command `python -I -B native_data.py call data.observed_schema_drift` in a fresh isolated source tree. It never invokes the wrapper's list or MCP modes, other methods, installs or network. Original compare/decode is loaded from a separate verified original source copy. Standard-library Python 3.12 is sufficient for this witness.

From this evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B verify_native_schema.py /path/to/exact/portable_pepe/native_data /path/to/exact/original/schema_drift.py > replay.actual.json
cmp replay.actual.json receipt.expected.json
```

The evidence-only source archive preserves the witness harness, exact source references, case hashes and receipt. It intentionally excludes the reviewed original/native source files, since the committed exact source references already preserve those bytes. A new runtime may serialize native output differently; semantic parity is checked in each run, while the original exact receipt compares native stdout hashes in this runtime.
