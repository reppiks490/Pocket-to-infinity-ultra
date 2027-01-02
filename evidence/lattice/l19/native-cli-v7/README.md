# L19-E native v7 fixed coverage receipt composition

Actual fixed linked CLI calls `data.utc_grid_coverage` and `data.interval_coverage_ledger` feed exact unmodified receipts into `doc.coverage_report`. Independently execute original root Lattice component and coverage report CLIs on identical inputs; compare full receipt semantics and complete HTML/text bytes and embedded hashes, except the root report raw transport hash intentionally absent from native response. Synthetic only; observation-only and external completeness unverified. No browser/device accessibility or JS variable-report binding claim.

54 linked compositions (48 deterministic generated +6 distinct fixed), 162 actual native +162 actual root positive CLI calls; independent 290 half-open interval segment checks and grid classifications, escaped static table inspection. Five altered receipts and duplicate input key refused. Actual exact 1,048,576-byte native report input accepted; +1 byte refused. A real linked 1,568,039-byte receipt generated through native interval CLI was refused by native doc but accepted by root report, establishing gateway cap rather than a source failure. 173 native and163 root total actual CLI calls per witness run; no new unittest method credit.

From verified evidence directory:
```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B witness.py /path/to/exact/native_data /path/to/exact/original_3_modules | cmp - receipt.expected.json
```
Original folder must contain exact grid_coverage.py, interval_ledger.py, coverage_report.py. Wrapper plus all 29 imports must be exact authorized pinned bytes. Source payloads deliberately not embedded; witness verifies exact source SHA/Git blob/size before copying to isolated execution dirs. No generic dispatch, installations, external services, credentials or deployment. Claim #1 comment 8249118393; native v7 #313 landed main 61f4d7647e95531742b02afe20cd54f161b6f595, root #145 1a142625bf50719a9d95cb099c72c9fa31800ccf.
