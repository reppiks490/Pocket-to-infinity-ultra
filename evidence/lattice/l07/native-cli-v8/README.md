# L07-G — native v8 fixed foreign-key CLI continuity

Claim #1 comment 8250410744. Exact main db0b6da960390bb640a1d09b0a73bb60f70e61ae (#340), wrapper Git blob cce25a34dc29b97a8abab03416de867aa5f4c27e. Prior L07-E v5 evidence at #123 head b9bd1150138e0e41388ea8728b711513ba09dc58, archive Git blob d066416c4ab466bbde285d07ba5659545c9d5a60, SHA-256 61f8b3b9cc973ec5b97316303dde5991193f7396e70d8dd8b6dca1e2563014f4. Prior receipt included unchanged. Original FK producer SHA-256 38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17 unchanged.

All 39 wrapper/static import files matched exact Git blob, SHA-256 and byte counts; all 39 applicable entries match the exact upstream SHA256SUMS (47 entries total; eight unrelated verifier scripts not fetched or executed). 29 imports byte-identical to previously reviewed v7; 24 byte-identical to L07-E v5. Nine new import files reviewed in full as source text before execution: rational_polynomial_gcd, business_day_plan, literal_paste_preview, silent_edit_cues, rename_fields, date_claim_compare, gauge_intervals, revision_anchors, logical_pages_html. Each has standard-library imports, local deterministic functions and inert constant/regex definitions; the wrapper's new routes were inspected but not invoked. The full wrapper import boundary is pinned and its exact elevated source inventory captured; no dynamic dispatch beyond the literal fixed route, no MCP serve/list or other routes.

The exact same 121 v5 cases ran on v8: 106 accepted paired direct/native CLI results and exact per-case request/canonical/direct/native-stdout hashes match; 14 paired refusals with identical input hashes and both no stdout; one above-cap refusal (direct accepted) repeated. Exact at-cap (1 MiB) included in the 106 accepted. 121 direct + 121 native processes per replay. Independent brute typed child matcher unchanged. No newly credited tests, nor qualification of native v8's other operations.

Extract archive; from its root run:
```
sha256sum -c SHA256SUMS
python -I -B verify.py > replay.json
cmp replay.json RECEIPT.json
```
Only original reviewed source copies under native_data/ are included for offline replay, not new shared source. Python standard library only. Synthetic local CLI evidence; no host/provider/network/credential/MCP/live integration/production deployment, referential mutation, source completeness, security-certification or general route claim.
