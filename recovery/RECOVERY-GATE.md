# ULTRA portability recovery gate

This is an independent reconciliation lane. It does not replace the original archive recovery owner or another active Codex branch. Do not change main or execute downloaded artifacts while evidence remains incomplete.

## Current evidence (2026-12-30 UTC)

- ULTRA export commit: `cc875125b88beb9a8ab4e08d9020bb86843947c3`.
- The Git checkout claims 83 separate first-party offline calculation IDs. Keep their receipts and source provenance distinct from the historical catalog. Do not sum the 83 with existing routes until overlap and behavior are checked.
- Export manifest reports 1,954 mixed invocable records, including 1,000 historical web routes and provider/VM-dependent entries. This is not an independent portable executable count.
- The archive manifest describes 18 parts and a separate supplementary package. The snapshot was created at 02:18:38 UTC; the U2 activation report records approval at 20:50 CT (02:50 UTC) and subsequent results. The snapshot alone cannot establish that later changes survived.
- The owner has a separate reviewed portable source baseline. It must be reconciled using exact authorized source bytes, not by assuming ULTRA's historical 1,000-route source contains the newer work.
- The owner confirmed the repository should remain public. Public source and sanitized releases are permitted; private data and credentials remain excluded. Do not paste private archive links, credentials, personal file IDs, or access tokens into Git, issue comments, logs, or this document.

## Recovery order

1. Preserve all existing commits and both source lineages. Do not delete the VM or source archives before independent recovery and integrity checks.
2. Confirm durable storage with the owner-approved audience and independently sanitized public contents for archive parts, the supplementary package, and a distinct post-snapshot delta. The currently claimed archive owner retains transfer ownership.
3. Record exact verified byte sizes and SHA-256 digests; verify every part and the whole archive using an authorized safe preparation process. Only record sanitized evidence, not private locators.
4. Confirm that all required source and the catalog database are recoverable from approved storage. Keep downloaded third-party artifacts quarantined and do not execute them by default. Rebuild only approved compatible dependencies under the existing review policy.
5. Compare exact recovered source against the separate reviewed portable baseline by identifiers, source digests, behavior, licenses, and independent receipts. Preserve non-overlapping, reviewed work. Quarantine unknown or unsupported routes, credentials, arbitrary dispatch and unsuitable security tooling.
6. Reproduce the local tests on a fresh authorized host and validate actual output for each newly claimed tool. A successful import, help command, inventory listing, or plan is not proof of useful execution.
7. Deliver one new reviewed source version with the original design, a clear version/commit, a manifest, checksums and reproducible test evidence. Keep the public deployed site unchanged until its owner approves the exact release.

## Evidence contract

`checkpoint-evidence.mjs` is a dependency-free, non-executing review helper. It checks supplied evidence fields and refuses to invent a combined executable count. It does not authenticate evidence or inspect archives. Its complete result still requires independent review.

Run the 14 synthetic controls in a trusted Node environment: `node recovery/checkpoint-evidence.test.mjs`. The underlying pure JavaScript controls were evaluated independently before this commit. No downloaded code was executed, no artifact transfer was performed, and no new route count is claimed.

Current disposition: **HOLD** for a complete portable ULTRA release; the existing reviewed source baseline remains intact.
