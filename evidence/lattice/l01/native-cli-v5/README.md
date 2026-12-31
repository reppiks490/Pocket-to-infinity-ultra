# L01-G exact native v5 schema CLI continuity

170 actual fixed synthetic CLI cases from the exact L01-F v4 witness, now repeated against reviewed v5. 144 valid comparisons (128 generated +16 fixed) and 26 negative refusals. Full case receipts exactly identical to v4, including input/output hashes, semantic parity and refusal behavior. No new unittest methods; no unrelated operations invoked. Source files not embedded: recover authorized exact wrapper and 24 imported files at pinned main and original schema from pinned L01; verifier refuses altered source before execution.

From this evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B verify_native_schema.py /path/to/exact/native_data /path/to/exact/original/schema_drift.py | cmp - receipt.expected.json
```
Only literal fixed command python -I -B native_data.py call data.observed_schema_drift. Evidence ZIP preserves v4 baseline exact receipt, new receipt, complete pins and independent witness; no private inputs. Claim #1 comment 8248059549. Native v5 scope only, no production or integration claim.
