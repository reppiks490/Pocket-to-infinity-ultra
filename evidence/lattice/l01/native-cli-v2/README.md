# Lattice L01-D · Changed native wrapper schema CLI regression witness

Evidence-only addition for #223 native kit v2 on main 29d3c62e77c801692df01c6a90128938d8e7ed0e, #72 original source/parent 36343da22e40c3eb5b13bd2c89aeeb21576b4e20, claim 8245591466. All eight exact source files read in full and reviewed before execution, seven literal wrapper import pins and Git blob identities verified. Original reviewed schema source unchanged. Old native wrapper receipt does not cover new wrapper; this run independently checks new bytes.

Unchanged prior L01-C synthetic witness harness case generation, literal command, original semantic comparator and independent Fraction-rate oracle; only source pins and receipt claim/commit metadata updated. 170 actual fixed schema CLI invocations: 144 valid semantic matches (16 fixed, 128 generated), 26 raw negative matching refusals (exit1, no stdout, exact generic stderr). All 170 per-case input/output hashes and observed results exactly equal earlier receipt, despite new wrapper bytes and four new imports. No new unittest methods. Covers typed values and boundaries, exact input-byte cap, invalid duplicate/nonfinite/nested/overbound/refused inputs. No other native methods, MCP server, registration, installs or external changes invoked.

## Reproduce

Recover and inspect exact source bytes from immutable references in MANIFEST.json; verify all eight reviewed imports and separate original schema. This evidence-only archive intentionally excludes native/original source payloads. Original immutable GitHub refs preserve them. The fixed harness refuses any source pin mismatch before execution, copies verified inputs to isolated temp directory and invokes only literal reviewed schema CLI with stripped environment. No user-selectable operation.

From this evidence folder:

    sha256sum -c SHA256SUMS
    python3 -I -B verify_receipt.py | cmp - evidence.expected.json
    python3 -I -B verify_native_schema.py /path/to/exact/native_data /path/to/original/schema_drift.py > replay.actual.json
    cmp replay.actual.json receipt.expected.json

Recorded receipt qualifies exact reviewed source and synthetic cases only. Not general repository security, native desktop/runtime installation, MCP server or unrelated operation qualification. Alternate runtime serialization may differ; each run independently evaluates semantic equality.
