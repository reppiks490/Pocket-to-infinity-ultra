# L01-I native v7 schema continuity
Claim #1 comment 8249266418. Exact #313 merged main
61f4d7647e95531742b02afe20cd54f161b6f595.
170 actual fixed synthetic CLI cases from exact L01-H v6, repeated
against reviewed v7: 144 valid comparisons (128 generated +16 fixed)
and 26 matching negative refusals. Full per-case receipts identical
to v6, including canonical semantic result, raw stdout/input hashes
and refusal behavior. Zero new unique methods; unchanged generator
and literal source operation. No claim of other v7 native routes,
MCP, private-PC adoption, live route, source completeness, browser,
installations, credentials, provider or deployment.

Acquire exact reviewed native files from portable_pepe/native_data/
at the pinned main and standalone schema producer at its original pin
in MANIFEST.json. Inspect source as data first; verifier refuses changed
source before execution. Source files not embedded in this evidence ZIP.
Only fixed command python -I -B native_data.py call data.observed_schema_drift.
From this evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B verify_native_schema.py /absolute/exact/native_data /absolute/original/schema_drift.py > /tmp/l01-i-replay.json
cmp /tmp/l01-i-replay.json receipt.expected.json
```
Prior exact v6 case receipt retained for independent comparison.
