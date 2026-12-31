# AQ12 V3-A: evidence-linked synthetic audit manual

Fixed offline Python CLI builds explicit before/after technical manuals from three reviewed Alpha-Quarry V3 result contracts. It verifies receipt-byte SHA-256, fixed declared producer commit, and a bounded independent projection of each typed result before linking it. The supplied claim's exact text is preserved and escaped; the system does not infer whether the receipt supports the claim, does not authenticate actual source or legal rights, and does not execute receipt content. No networking, tool dispatch, rendering browser, external data, registry, deployment or live trading.

## Run

```
python -B audit_manual.py < example.json
python -B audit_manual.py < example-no-repair.json
python -B test_audit.py
sha256sum -c SHA256SUMS
```

`example-after.html` and `example-after.txt` are exact static renderings from `expected.json`. The previous report, current uncorrected report, corrected report, exact original claim/receipt IDs, expected hash, actual hash, evidence dispositions, reference counts and repair witnesses remain available in the JSON. No browser/screen-reader/print trial verified.

## Schema and scope

Strict JSON request: schema `AQ12-V3-A-audit-manual-1`, old and new editions each with title, evidence and claims; apply is a literal boolean, mappings are explicit {from,to} evidence IDs. Each evidence entry has id, type, source_commit, receipt_json (exact UTF-8 text), sha256. Each claim has id, statement and references [{evidence_id,type,sha256}]. IDs are stable lowercase ASCII slugs, at most 39 characters. Input 2 MiB, each receipt max 200,000 bytes, 24 evidence entries, 20 claims, 8 references/claim, and 24 explicit relocation mappings. Fixed supported types and producer commits:

- aq04-paired (#106 b425042e931c968d49aea9682ef9b90fe5490b5d): exact UTC contiguous epoch-aligned bin/rollup coverage, four-state duration partition, integral difference and paired mean conservation independently checked; projection reports known support and explicit unit, no inference outside common support.
- aq08-contrast (#116 269f98f5df85e0572abfdf2dc22c5477941b75ef): same coherent SI unit and dimensions, covariance matrix PSD/rank for two inputs, exact signed variance contributions, direct difference/margin/threshold and 3x3 propagated covariance agreement; projection reports descriptive exact k threshold relation, no statistical interpretation.
- aq01-revision (#119 bb022d24b3bb1eccf4b39a7ec82547446bf6cc64): normalized record declaration hashes recomputed, each claim/reference candidate identity/index/status/occurrence/hash set and transition checked against both editions; projection reports changed/withdrawn/introduced/unchanged statements and unresolved identities, not factual support or source rights.

The producer examples in this package are exact GitHub bytes; the caller-supplied receipt hash and producer ID are binding declarations, not proof of origin. The projections deliberately validate only their documented fields, not every unprojected producer field or original measurement/input. Unsupported or inconsistent receipts are marked invalid and cannot be linked. Duplicate IDs, invalid global schema, unapproved repair mappings, invalid identifiers and excessive bounds refuse with exit 2. Receipt text is parsed as data only; HTML from prior producers is ignored.

Valid evidence sections use stable anchor `e-ID` while claims use `c-ID`; invalid evidence sections are `i-ID`, never a valid claim target. A reference hash/type mismatch is represented as a durable broken `x-claim-index` target; missing evidence is retained as an explicitly broken `e-ID` target. Missing/invalid receipt states remain in the structured ledger, even when they cannot be linked. No silent redirection. Only an explicit apply=true mapping may relocate a removed old valid receipt to an existing new valid receipt of identical type and exact digest. Original claim remains unchanged; final reference ledger records effective ID. Wrong expected hashes, alternate receipts and absent targets cannot be repaired. The existing AQ12 reference repair updates internal reference data only and preserves broken/missing cases. Existing manual compiler escapes HTML.

Demonstration: two caller-authored synthetic claims reference all three exact producer receipts. Renaming paired-old to paired-new alone leaves exactly one missing reference (2 of 3 resolved); explicit same-byte relocation restores that one (3 of 3 resolved) and creates no active redirect. Paired 31/60 seconds common, exact mean difference -109/62 m; contrast difference 2 m and variance 3 m²; threshold² 12, margin² 4, below; dossier one introduced/changed/withdrawn claim and one missing identity. All descriptive projections.
