# L01-K native v8 schema continuity
Claim #1 8250405522; exact #340 main
db0b6da960390bb640a1d09b0a73bb60f70e61ae.
170 actual fixed synthetic schema CLI cases from L01-I v7 repeated
against the exact v8 wrapper. 144 valid comparisons (128 generated
and 16 fixed) and 26 negative refusal controls. All per-case receipts
remain identical to v7, including request and raw stdout hashes,
canonical semantic output and refusal behavior. Zero new unique
product methods; the 41 fixed descriptor count is static, not
qualification of all routes.

Acquire exact source from portable_pepe/native_data/ at pinned main
and original standalone schema producer from pinned L01 commit in
MANIFEST.json. Inspect sources as data first. Source files not embedded;
verifier refuses modified source before execution. The sole literal
invocation is python -I -B native_data.py call data.observed_schema_drift.
From evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B verify_native_schema.py /absolute/exact/native_data /absolute/original/schema_drift.py > /tmp/l01-k-replay.json
cmp /tmp/l01-k-replay.json receipt.expected.json
```
Prior exact v7 receipt retained. No other route, MCP, private PC,
host, install, credential, network/provider, browser/device,
deployment or source completeness claim.
