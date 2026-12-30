# T-011 · Offline composition

The integration starts at main `40e3f87147aac02f4ae0dcc49da116c98266f04c` and preserves the prior research branch at `7991978329b7f8b8dba98089ec6a6a9998a73904`. Branch registration is `c91d83044f8ed61a80130181e1a7385e883b91cf`. No shared registry, release or current site changes.

## Compatibility checkpoint

The updated queue reads the three U2 outcome files, the dated activation report and the frontier follow-up through the same pin checks as the original reports. It reconciles 17 reported passes across 107 records, one failed wheel dependency, one weights hold and one study-only outcome. It cross-checks all 50 frontier names and ranks. These are historical, not local execution receipts. See [snapshot](receipts/queue-summary.json). Earlier reports document the state of their own revisions.

`bash tests/verify.sh` passed all 155 inherited integration tests, 83 offline execution comparisons and 83 negative controls. `python3 -IBS pocket.py queue` requires no registry. The activation policy remains unchanged. The historical inventory in HANDOFF.md is retained for provenance.

At main 40e3f87, ACCESS.md has 280 contiguous chunk links out of 501. Issue #5 records the Astra T-001 claim. The first part downloaded into quarantine was 52,428,800 bytes and began with the Zstandard magic. Its observed SHA-256 was `42de51055bc235e21e3ea871df422037d929412478c3cf7af066e3840539cf90`. No matching new per-part manifest was available at that revision. The older 13-part manifest must not be applied to 501 parts. No extraction, activation or release occurred.
