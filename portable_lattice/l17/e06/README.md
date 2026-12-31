# E06 / L17-A · Provenance-gated source claim reconciliation

Fixed, original offline workflow: compare exact supplied dataset claim-set digests, audit declared L17 lineage and L05 revision-stream continuity, then invoke L18 compatible measurement diagnostics **only when all three gates qualify**. No external artifact read, claim of provider truth/completeness, chosen authoritative measurement or latest revision inference. Use synthetic labels and rows only.

From standalone source ZIP root (Python 3.10+ standard library):

```sh
python3 -B -m portable_lattice.l17.e06.provenance_claims < portable_lattice/l17/e06/example.json
python3 -B -m unittest -v portable_lattice.l17.e06.test_provenance_claims
```

Request exactly datasets, steps, claim_rows, tolerance, optionally revision_windows. Datasets and steps adhere to L17 (dataset_id, sha256, kind external/generated; step_id, inputs/outputs). Claim rows exactly dataset_id, sequence (safe positive integer), claim (L18 exact measurement_id, window_start/end, unit, source_id, revision_id, value plain decimal string). Tolerance exact nonnegative decimal string. L18 validators are applied without numerical comparison until the gate qualifies. 2,000 claim rows, ≤2,000 explicit revision windows, 2 MiB UTF-8 CLI input, 32 MiB serialized output, all original component bounds apply. Malformed inputs, duplicate JSON keys, numeric float values and nonfinite constants refuse (exit 2 fixed stderr JSON and empty stdout). A valid diagnostic request with a blocked gate exits 0; reconciliation and its stage receipt are null.

## Exact bindings and gate

Every dataset declaration denotes a **synthetic claim-set binding**, not an arbitrary physical-file checksum. Group rows by dataset_id and sort each full row by its ASCII Python JSON serialization with sorted keys, no optional whitespace, escaped non-ASCII and no LF. Serialize sorted row array with same rules; SHA-256 of ASCII domain `pocket-lattice-e06-dataset-claims-v1`, zero byte, canonical array. Raw decimal spelling and multiplicity preserved in the hash, as are sequence values and every claim field. Empty declared dataset is bound to the empty array. An unknown dataset reference or any digest mismatch blocks comparison. Exact matching hash is a supplied-byte consistency check only.

Stream ID is SHA-256 of ASCII domain `pocket-lattice-e06-stream-v1` + zero byte + canonical [measurement_id,source_id]. Revision ID is SHA-256 of `pocket-lattice-e06-revision-v1` + zero byte + canonical [stream ID,original revision_id]. Payload digest is SHA-256 of `pocket-lattice-e06-payload-v1` + zero byte + canonical claim fields except revision_id, with decimal value normalized by pinned L18 exact decimal semantics. Equivalent decimal spellings therefore preserve semantic repeat/revert detection but still differ in raw dataset binding. Original dataset/sequence/measurement/source/revision identity and resulting hashes are retained per row, sorted deterministically. No ambiguous delimiter concatenation. Distinct streams may legitimately reuse original revision IDs.

If supplied, revision_windows are unique stream entries exactly measurement_id,source_id,start,end (inclusive positive integers); all observed events must be in their declared window. Explicit absent streams can reveal gaps. Without windows, L05 derives 1..maximum observed sequence per stream; trailing/unobserved absence cannot be established. L05 preserves exact duplicate events, diagnostic repeated payload/reversion, missing ranges, conflicts. Any gap or conflict blocks comparison; identical duplicate events and proven semantic repeats/reversions do not themselves block. Valid structural lineage requires known references, exact producer declarations, no cycles; invalid lineage blocks comparison. All blocker categories are retained.

L18 compares all supplied claims if qualified, preserving same-source variants, exact context separation, numeric disagreement and no latest selection. A structurally qualified gate may have zero comparable groups; this is not success of a substantive comparison or authoritative truth. Output stage hashes bind canonical input and output per stage, including null reconciliation receipt when withheld, and raw CLI request hash separately. No data source accessibility or completeness inferred beyond the declared synthetic rows.

Synthetic fixture two sources with a semantically repeated digest (0.1 → 0.10), a distinct transition to 0.4, then reversion to 0.1 under distinct original revision IDs; source B 0.2. Total spread 0.3, cross-source spread 0.2, disagreement over 0.05 tolerance. Context mismatch remains separate; gap, cycle, unknown dataset, digest mismatch and revision conflict each suppress L18 invocation, tested with a sentinel mock.

Exact L20 source ZIP SHA 795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f. Three original source files vendored unchanged for standalone execution, pinned in root MANIFEST.json. Assessed main 0cb976ad6c994b1e8c451836781da85c279d9166, claim 8244333403.
