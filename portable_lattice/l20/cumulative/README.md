# Pocket to Infinity · Lattice L20-E cumulative offline capsule

One portable archive preserves 23 original byte-identical, reviewed source and evidence ZIPs. It includes the original L20 combined source (L01–L19 and E01), L20-B (six supplemental source packs), all 19 subsequent lane enhancements, and the L20-C/L20-D joined-source and runtime portability evidence packs. Nothing overwrites the original archives. This is a self-contained source delivery, not an installed application or live-service deployment.

## Run the exact fixed acceptance profile

1. Compare the outer release SHA-256 against its trusted publication receipt. Extract to a new empty directory using a trusted ZIP reader.
2. Enter `portable_lattice/l20/cumulative/` inside that directory.
3. Use Python 3.12+ standard library (the actual replay here uses Python 3.12). No dependency installation, network access or credentials needed.
4. Run:

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -v test_cumulative
python3 -I -B verify_cumulative.py > replay.actual.json
cmp replay.actual.json replay.expected.json
```

The fixed verifier accepts no runtime arguments or manifest command strings. It pins the source manifest, verifies all 23 original archives by SHA-256/size/exact member SHA-256 and CRC, and checks unsafe paths, duplicates, case-fold collisions, symlinks/special files, encryption and size bounds. It checks the six embedded supplemental source ZIP inventories before any execution. It extracts only individually pinned archives into distinct private temporary directories, never joins them or modifies original bytes. It invokes only the literal reviewed test/fixture entrypoints, never caller-supplied code. Original L20 and B acceptance receipts are compared byte-for-byte. L20-C and D are preserved and integrity-checked as evidence; their historical tests are not re-counted here. Recheck exact remote immutable commits and archive path/size/blob identity in REMOTE_READBACK.json; the archive SHA-256s remain independent local readback checks.

Replay accounting: 230 original acceptance methods + 58 supplemental component methods + 193 newer methods = 481; another four previously existing B verifier regression methods = 485 existing methods. 49 exact CLI fixture comparisons (21 + 6 + 22). Seven new L20-E verifier methods are tracked separately, not added to earlier component counts. Fresh outer-extraction replay repeats methods, not additional unique tests. All results concern supplied synthetic fixtures; no live datasets, installation, native runtime, deployment, inferred completeness or performance guarantee.

## Capability index

| Lane | Original capability | Subsequent refinement (separate archive) |
|---|---|---|
| L01 | Flat schema drift | Chunked profile merge |
| L02 | Typed multiset snapshot delta | Verified replay |
| L03 | UTC grid observation coverage | Multistream coverage |
| L04 | Bitemporal known/effective selection | Fixed visibility timeline |
| L05 | Revision audit | Continuity accounting |
| L06 | Missingness/co-occurrence | Stratified audit |
| L07 | Foreign-key integrity | Impact accounting |
| L08 | Versioned coded crosswalk | Two-stage typed composition |
| L09 | Interval ledger | Capacity audit |
| L10 | Survey flow denominator | Eligibility bounds |
| L11 | Group split | Stability audit |
| L12 | Attrition | Balanced selected-wave cohort intersection |
| L13 | Data dictionary | Dictionary delta |
| L14 | Inert table format | Split/assemble chunks |
| L15 | Nested positional JSON shape | Wildcard array item shape (L15-C); L15-B parity witness in B |
| L16 | JSONL quarantine | Split/restore custody |
| L17 | Provenance DAG | Lineage impact |
| L18 | Exact reconciliation | Interval bounds |
| L19 | Coverage report | Comparative dashboard |

L20 contains E01 fixed evidence pipeline. L20-B contains E02–E06 fixed reviewed pipelines and L15-B parity witness. L20-C documents an earlier explicitly joined-source test; L20-D documents the earlier two-runtime locale/timezone matrix. Their historical evidence must not be read as covering every newer source in this capsule. Integration beyond isolated acceptance belongs to a separate qualified joined-source mission.

To use a specific component, verify its nested archive SHA against SOURCE_MANIFEST.json, extract only that archive into an empty folder, read its own README and exact example input/expected output. Original L20 contains the fixed original tools; L20-B contains six separate nested ZIPs. For a newer pack, the fixed fixture and CLI module paths are literal in verify_cumulative.py's FIXED index. The capsule verifier does not accept arbitrary operation names, user-supplied code, inputs or shell commands. Individual tools' own CLIs and constraints are documented in their original READMEs.

Base a95d82db1019157b0c17f49c13caba6b03be8b21; L20-E claim issue #1 comment 8244934997. Exact immutable source refs, map to PRs, archive and member digests: SOURCE_MANIFEST.json. SHA256SUMS covers these capsule files and exact original archives; outer release digest is independent of this internal checksum list.
