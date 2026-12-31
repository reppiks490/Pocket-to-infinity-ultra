# L01-H exact native v6 schema CLI continuity

170 actual fixed synthetic CLI cases from exact L01-G v5, repeated against reviewed v6. 144 valid comparisons (128 generated +16 fixed) and 26 matching negative refusals. Full case receipts exactly identical to v5, including input/output hashes, semantic parity and refusal behavior. No new unittest methods; no unrelated operation invoked. Source files not embedded: recover authorized exact wrapper and 26 imported files at pinned main and original schema from pinned L01; verifier refuses changed sources before execution.

From this evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B verify_native_schema.py /path/to/exact/native_data /path/to/exact/original/schema_drift.py | cmp - receipt.expected.json
```
Only literal fixed command python -I -B native_data.py call data.observed_schema_drift. Evidence ZIP preserves exact v5 receipt, new receipt, complete pins and independent witness; no private inputs. Claim #1 comment 8248687971. Native schema v6 scope only, no production or integration claim.
