# Optional typed execution evidence
Default Pocket operation remains unchanged. Operators who want a local redacted evidence ledger can run the optional MCP entry point from the extracted plugin folder:

```sh
python3 source/execution-bridge/evidence_stdio.py --bundled-catalog source/remote-registry.json.gz --evidence-log /path/to/existing-directory/evidence.json
```

This is a local stdio MCP server, not the hosted app. Set the MCP host command/arguments accordingly; do not replace an existing running session without approval. Use `--fixture` for synthetic tests. Every tool receipt (including plans and failed attempts) is projected into a typed, redacted entry with an explicit capture class. No arguments, raw result, error text, account name or credentials are persisted. Digests can still reveal guesses of low-entropy data, so keep ledgers private. Never upload a ledger without review.

The runtime identity hashes actual local runtime source and supplied bundled registry bytes. An existing ledger refuses source or Python version changes; preserve the old evidence and start a new ledger for a changed runtime. The hash chain binds capture time, sequence, receipt, runtime and prior head. It is not a signature, trusted timestamp, external provider attestation, or proof of trading/data accuracy. Separate fixture/import labels never become runtime success receipts. If a result is computed or fetched but saving fails, the tool returns `JOURNAL_FAILED_DO_NOT_REEXECUTE`; do not rerun automatically.

Save the returned `evidence_head_sha256` independently of the ledger to detect truncation and recomputed tampering. On restart, supply that value via `--expected-head`.

```sh
python3 source/execution-bridge/evidence_manifest.py verify evidence.json --expected-head <external-head>
python3 source/execution-bridge/evidence_manifest.py export evidence.json --expected-head <external-head> > reviewed-redacted-export.json
python3 source/execution-bridge/evidence_manifest.py replay evidence.json --expected-head <external-head> --request-id <receipt-id> --result-json separately-saved-result.json
```

Replay compares a separately supplied result's Python canonical JSON digest to the recorded one; for workflow receipts the result digest covers the complete ordered step receipts. It does not execute any tool or retrieve missing results. Canonical hashing uses the current portable Python bridge, not a cross-runtime JSON standard.

An interrupted process can leave a lock and either the previous complete ledger or an unconfirmed complete appended tail. Do not delete locks automatically. After independently confirming the prior writer is no longer active, inspect the ledger with:

```sh
python3 source/execution-bridge/evidence_manifest.py inspect-recovery evidence.json --expected-head <previous-external-head>
```

This checks that the supplied prior pin is on the current hash chain; it never trusts an unconfirmed suffix by itself or removes the lock. Review evidence and the prior process; only an operator can decide whether to preserve and accept the candidate head. A missing or corrupted ledger is refused rather than silently reconstructed. File replacements use fsync, atomic rename and one writer lock. Same-directory local files are required. On POSIX, the containing directory is fsynced; no Windows power-loss or network-filesystem durability claim. Ledger is capped at 16 MB and 50,000 records; preserve the previous head when rotating. Filesystem access controls and independent pin custody remain necessary.

## Compare independently pinned receipts across runtime revisions

`python source/execution-bridge/evidence_manifest.py compare OLD.json --expected-head OLD_HEAD --request-id OLD_ID --other-manifest NEW.json --other-head NEW_HEAD --other-request-id NEW_ID`

The command reads both ledgers without writing or executing tools. It requires matching route, execute mode, success status and exact input hash for a result-hash comparison. MATCH is not authenticity, independence, or provider replay proof. Both capture classes remain unchanged, including FIXTURE and IMPORTED_UNATTESTED; runtime differences and repeated identities are explicit. Refuse missing/mismatched pins. The evidence stdio entrypoint also checks current source bytes both before dispatch and before recording; a change before dispatch refuses the call, and a change after dispatch leaves the receipt unrecorded with JOURNAL_FAILED_DO_NOT_REEXECUTE. This is observed files at checkpoints, not process memory attestation or a guarantee against a change-and-revert between checks.

## Workflow checkpoint evidence (v16 onward)

The evidence capture entrypoint records paused and canceled workflows, branch/dependency skips and resumed prefix counts. Paused runtime receipt class is `PAUSED_WORKFLOW_RECEIPT`, not completed execution; canceled is `NO_SUCCESS_RECEIPT`. Fixture and imported labels remain unchanged. Pending steps are identities only, and replayed prefix count is reported as declared by the workflow engine, not a separate proof of independent execution. The checkpoint digest must match the exact projected prefix, workflow hash and portable runtime format. Skipped steps cannot claim attempt or result digest; each successful nested receipt must retain all three false production/write/paid/trading authority flags. Legacy evidence ledgers without progress metadata still verify against their original external pins; no automatic migration or rewriting. New runtime source changes require a new capture ledger as before.

The optional evidence entrypoint uses the same bounded strict JSON-line parser as the default MCP server; duplicate members, malformed UTF-8, non-finite/deep frames, and oversized frames are refused before dispatch. Evidence and runtime-source snapshots are opened as bounded regular files and checked for identity/size/timestamp changes across the read. This is not protection against an administrator rewriting files and restoring metadata; keep external head pins.

### Scoped step replay and cross-runtime comparison
python evidence_manifest.py replay-step LEDGER --expected-head HEAD --request-id ID --step-id STEP --result-json VALUE.json checks only a delivered successful workflow step's exact Python result digest. Paused/partial/legacy-unknown coverage remains partial; skipped, pending and failed steps are refused. A matching digest is not authenticity.

python evidence_manifest.py compare-worker-local LEDGER --expected-head HEAD --request-id ID --result-json PYTHON_VALUE.json --worker-receipt WORKER_RESULT.json --worker-receipt-sha256 PIN compares explicitly supplied direct local results. The Python original value must match its pinned ledger receipt; raw Worker receipt bytes must match a separately retained SHA-256 and its result digest must verify. Only safe integral JSON values and ASCII object keys, identical route and exact input digest. Fractional, unsafe integer, signed-zero values, public provider receipts and mismatched hashes are refused. No provider call, independent replay or authenticity is implied. Worker artifact remains externally supplied/unattested.


### Compare independently pinned ledger snapshots

Use `python source/execution-bridge/evidence_manifest.py compare-lineage old.json --expected-head OLD_PIN --other-manifest new.json --other-head NEW_PIN`. Both complete snapshots must verify against separately retained pins. Results distinguish IDENTICAL, EXTENDS, ROLLBACK, DIVERGED and NOT_COMPARABLE_RUNTIME, and report the common entry count/head plus redacted evidence class counts in each divergent suffix. An appended fixture/import does not gain a runtime grade. Runtime identity changes are not a fork or rollback claim. Exit 0 means identical/append-only, 1 means rollback/divergence/runtime comparison unavailable, and 2 means invalid or unavailable input. No ledger is modified, no result is re-executed, and identity, operator intent, independence and authenticity are not inferred from a hash chain.

### Workflow step provenance (optional extended projection)
New evidence captures retain a step's own request ID, input hash, start/finish
timestamps and duration when present in the runtime receipt. The ledger checks
unique request identity and chronological containment within the workflow,
without interpreting elapsed wall-clock time as provider freshness or proof of
authenticity. A partial workflow still exposes a successfully completed
independent step for exact result-hash comparison; the overall result is not
promoted to complete. Older manifests without these optional fields remain
readable by the updated verifier, with their original chain hashes unchanged.
An older verifier that does not recognize these optional fields may refuse a
new export; use the verifier bundled with the export rather than stripping
fields or rehashing historical records.

## Compact embedded catalog identity
The portable gzip registry can be a compact stub while the actual rows are embedded in `Pocket-Galaxy.html`. New evidence identities bind exact bytes of both files and refuse missing or malformed embedded indexes. Old ledgers remain independently verifiable against their own pinned head; do not continue a ledger across a changed source identity or relabel historical receipts. This fingerprint is local hash integrity, not provider authentication or attestation.
