# Pocket Lattice L05 · Immutable revision-sequence audit

Offline, deterministic evidence audit over declared entity-local positive sequence numbers. It detects duplicates, missing ranges, revision-ID collisions, conflicting sequence positions, repeated digests and returns to prior digests. It does not reconstruct missing events, select a winner, verify source payload bytes, enforce storage immutability, connect to provider systems, or infer data availability from a digest alone.

## Run

Python 3.9+ and its standard library.

```sh
python3 revision_audit.py < example.json
python3 -m unittest -v
sha256sum -c SHA256SUMS
```

Input is a JSON object with exactly `events` or `events` and `windows`. Each event requires exactly `entity_id`, `sequence`, `revision_id`, and `payload_sha256`: nonblank Unicode IDs (max 256 code points, no unpaired surrogates), positive integer sequence ≤ 2^53−1 (no booleans/floats), canonical lowercase 64-character SHA-256 hex. An optional `windows` array declares exact per-entity inclusive `start` and `end` bounds with unique entity IDs. All supplied events must fall into their explicit window. Explicit windows may include entities with no events; without windows each observed entity is audited from sequence 1 to its maximum observed sequence. Without explicit window, trailing absence and entirely unobserved entities cannot be detected. Maximum 10,000 events and 10,000 windows; CLI input ≤ 4 MiB UTF-8, duplicate JSON keys rejected, malformed input yields exit 2, fixed JSON error on stderr and no stdout. Successful CLI emits compact sorted deterministic JSON plus newline.

## API

`from revision_audit import audit`. `audit(events, windows=None)` returns:

- `window_mode` explicit/observed_end; `entities` sorted by entity ID with bounds, missing ranges (inclusive pairs; never expanded), conflicted sequences and the exact distinct conflicting events and cause codes.
- Identical event duplicates counted separately as additional copies, not distinct revision claims. Distinct events sharing a sequence position are conflicts, including a different revision ID with the same payload digest. A globally reused revision ID across any distinct event also invalidates those sequence positions. Conflict evidence is deterministic and no value is selected. A conflicted occupied sequence is not missing.
- `repeated_digest_sequences`: contiguous unambiguous sequence positions whose declared digest exactly equals the preceding position.
- `reversions`: the current sequence and nearest earlier occurrence of its digest in the same uninterrupted, conflict-free segment, only when the previous digest differs. Missing ranges and conflicts both terminate continuity, clearing prior-digest knowledge. Cross-gap or cross-conflict reversion/repeat claims are unproven, not inferred. Identical copies alone do not break continuity.
- `revision_id_conflicts` includes all distinct events claiming a reused ID, sorted by ID; `duplicate_events` records exact event and additional copies; `counts` gives aggregate input, unique events, duplicates, observed and conflicted coordinates, repeats and reversions.

A gap-free result covers the specified bounds only; it neither proves provenance nor completeness outside the audited scope. Conflicts are valid audit findings, not parsing errors. Input must be synthetic for this evidence package. No repository writes, runtime integration, dependencies or network needed.

Example: [A,A,B,A, missing, A, missing] over 1..7 (plus duplicate sequence-1 event). Repeat at 2; proven reversion at 4 with closest earlier A at 2; missing 5 and 7; no claim bridging sequence 5.

Source base `69ca61a43e267439fd10e0c803a3908a2ca6eb5f`, coordination claim 8243515301.
