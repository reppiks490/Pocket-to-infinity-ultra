# Lattice L01-F · Native v4 schema semantic regression
Evidence-only #276 main d83b2d5cfa0290192e9f01f77d5820ea4816b1af. Claim 8247260350. New wrapper and all 21 literal imports independently checked, including eight new modules; original L01 unchanged. Re-executed 170 fixed synthetic CLI cases on exact source: 144 positive matches, 26 matching refusals. All per-case results equal prior v3 witness. Zero new unique methods. No other operation or MCP invoked.

Verify the trusted archive SHA and extract to an empty directory. Acquire exact reviewed original/native source pins from MANIFEST.json; inspect code as data before use. Run from this evidence folder:

    sha256sum -c SHA256SUMS
    python3 -I -B verify_receipt.py | cmp - evidence.expected.json
    python3 -I -B verify_native_schema.py /path/to/exact/native_data /path/to/original/schema_drift.py > replay.actual.json
    cmp replay.actual.json receipt.expected.json

No installs, network, provider calls, registry changes, browser, device or live-service claims. Only the literal schema CLI case suite was run. Prior archive preserved and not replaced.
