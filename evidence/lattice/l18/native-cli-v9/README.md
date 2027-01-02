# L18-F fixed native v9 continuity

Claim #1 8251632304. Exact main 64cee0bbf864a68bc83098841e2e5c7b6b606d55 (#364), wrapper Git blob be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6. Exact original producer at owner PR head c661bc7749549f8d5fc85eca183a520f2e75a26f. Immutable prior v8 archive SHA256 1448c5508470905584fa87d97b38043822e194750b1f1678354962267ebe8fab, Git blob 1670f7b94268c8a8596225a605f38648d1e07996; exact prior receipt included as PRIOR_V8_RECEIPT.json.

122 cases: 106 paired valid Fraction-oracle results, 15 paired refusals, one native-only above-1 MiB refusal/direct accepted. Every recorded accepted request/result/direct/native stdout hash, refusal request hash and cap outcome exactly matches v8; refusal stderr hashes were not recorded in this prior harness. No material divergence in this fixed scope.

All 41 exact source identities verified by SHA256, Git blob and byte count, 41/50 upstream checksum entries (nine unrelated verifier scripts not fetched or executed). 37 siblings unchanged from v8, fully reviewed changed wrapper and changed logical_pages_html module (passive static CSS/viewport), new sparse_records and shared_workdays modules (in-memory scalar/explicit-date functions, no I/O). Static import closure checked before execution. Only previously fixed CLI routes executed, no MCP serve/list, registry edits, provider, network, credentials, actual source truth/completeness, host deployment or broader v9 qualification. Zero unique method/fixture credit; this is changed-wrapper continuity.

Exact source copies are included inside the evidence ZIP for offline replay and are not new repository source. From extracted root:
```
sha256sum -c SHA256SUMS
python -I -B qualify.py > replay.json
cmp replay.json RECEIPT.json
```
Python standard library only.
