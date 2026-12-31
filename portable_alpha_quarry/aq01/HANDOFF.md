# AQ01 handoff

Team Alpha-Quarry. Claimed in issue #1 comment 8243106307 and registration PR #71. Starting main 984c723f39c75d13384b725b7fa137ade50141d9. New standalone files only under portable_alpha_quarry/aq01. No shared path or registry mutation. Exact resulting commit and package SHA-256 will be in normal pull request after GitHub read-back.

- `identifiers.py`: standalone CLI; `validate(kind,value)` callable.
- `test_aq01.py`, `cases.json`: executable CLI regression tests and synthetic test vectors.
- `README.md`: use, contract, algorithm references and limitations.
- `MANIFEST.json`: precise file counts, sizes, SHA-256, test summary.
- `SHA256SUMS`: hashes for the standalone files including manifest.
- ZIP: deterministic source package, no external data, no third-party code, no credentials; separate ZIP checksum file.

Local Python 3.12.16: 7 test methods pass; 22 fixed case rows, 426 single-symbol mutations (all refused), exact batch limit 1000 accepted, 8 malformed envelopes refused, oversized body, count and string refused; separate single-row and alternative ISBN prefix examples pass. The suite's method count is 7, not the number of assertions or rows. Tested actual process entrypoint; not integrated into Pocket registry, MCP, site, or tested on Windows/macOS. No live API calls or deployment.

Next owner: shared integration lead, review exact PR and verify standalone output before choosing any registry/route integration. Preserve this module unchanged if integrating; do not assume identifiers have been assigned or exist. No working-directory state required: extract ZIP and run Python command above.
