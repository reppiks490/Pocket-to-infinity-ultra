# L08-G fixed native v9 continuity

Claim #1 8251632304. Exact main 64cee0bbf864a68bc83098841e2e5c7b6b606d55 (#364), wrapper Git blob be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6. Exact original producer at owner PR head 5a22008b4802112bad6de4c54625cef4b74d7708. Immutable prior v8 archive SHA256 91ef0c62962924255cae8a220fe55497e3a6a261b96a682b574e33c747904ad0, Git blob 88328ed9ec4b6f5d10d2a5dc4e657ccc3fba7003; exact prior receipt included as PRIOR_V8_RECEIPT.json.

189 cases: 163 paired oracle parity (including 30 permutations), 19 paired refusals, 6 native-only refusals/direct accepted, one existing lexical discrepancy. Exact per-case request/result/raw stdout/stderr hashes and exits match prior v8. The 623-character finite-real token (1. followed by 621 zeroes) remains accepted by native v9 but standalone root refuses with invalid_number; no fix attempted. The archived lexical input remains unchanged.

All 41 exact source identities verified by SHA256, Git blob and byte count, 41/50 upstream checksum entries (nine unrelated verifier scripts not fetched or executed). 37 siblings unchanged from v8, fully reviewed changed wrapper and changed logical_pages_html module (passive static CSS/viewport), new sparse_records and shared_workdays modules (in-memory scalar/explicit-date functions, no I/O). Static import closure checked before execution. Only previously fixed CLI routes executed, no MCP serve/list, registry edits, provider, network, credentials, actual source truth/completeness, host deployment or broader v9 qualification. Zero unique method/fixture credit; this is changed-wrapper continuity.

Exact source copies are included inside the evidence ZIP for offline replay and are not new repository source. From extracted root:
```
sha256sum -c SHA256SUMS
python -I -B qualify.py > replay.json
cmp replay.json RECEIPT.json
```
Python standard library only.
