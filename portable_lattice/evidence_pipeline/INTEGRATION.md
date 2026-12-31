# Lattice E01 integration and compounding mission contract

All 20 existing half-hour schedules were updated to use these explicit producer/consumer handoffs, unchanged cadence, independently confirmed active on 2026-12-31. This is the fixed data-evidence pipeline specialization, not a general workflow engine, registry write or release. Each increment emits machine-readable input/result SHA-256, actual assertions, limitations and exact source pins, preserves synthetic fixtures and rejects missing source/invalid evidence. No arbitrary execution or live calls. Do not treat future handoffs as already built.

- **L01 — Schema drift report:** L16 accepted flat records -> L01 schema drift -> L02 delta/L13 dictionary; prove that absent, explicit null, and type changes survive transport.
- **L02 — Snapshot multiset delta:** L16/L01 snapshots -> L02 exact typed key/multiplicity -> L05 revision audit/L18 conflict check; prove conservation before=unchanged+removed, after=unchanged+added (define unique changes separately).
- **L03 — Time coverage ledger:** L04 event timestamps -> L03 UTC grid coverage -> L19 coverage export and L20 E01 replay; measure duplicates, missing buckets and boundary inclusivity.
- **L04 — Bitemporal as-of retrieval:** L16 sanitized revision input -> L04 point-in-time selection -> L01/L02 version comparison/L17 lineage; prove future-known revisions cannot affect historical selection.
- **L05 — Revision sequence audit:** L02 delta + L04 explicitly ordered revisions -> L05 repeat/revert/missing sequences -> L17 lineage and L18 conflicting source claims; preserve original IDs.
- **L06 — Missingness co-occurrence:** L16 and L01 -> L06 per-field missingness/co-occurrence -> L10/L12 denominator accounting and L19; distinguish absent/null/empty/zero, report exact denominators.
- **L07 — Foreign-key integrity:** L16 accepted parent/child records -> L07 integrity audit -> L18 source comparison; assert orphan and ambiguous duplicate keys are never silently validated.
- **L08 — Crosswalk consistency:** L01/L02 changed codes -> L08 explicit crosswalk consistency -> L18 source reconciliation; use mapping version/validity, no guesses.
- **L09 — Interval conflict ledger:** L04 time slices -> L09 half-open interval conflicts -> L03 coverage/L19 report; conservation union<=sum durations, no endpoint double-count.
- **L10 — Survey response accounting:** L06 missingness -> L10 survey denominators -> L13 data dictionary/L19 summary; distinguish unknown/nonresponse from zero.
- **L11 — Reproducible split manifest:** L16/L02 stable IDs -> L11 deterministic split with group lock -> L12 cohort and L20 replay; prove input row permutation changes neither assignment nor held-out group.
- **L12 — Panel attrition tracker:** L04 known-as-of waves + L06 eligibility/missingness -> L12 panel attrition -> L13/L19; prove cohort membership counts reconcile and re-entry not mislabeled.
- **L13 — Data dictionary renderer:** L01 schema + L06/L10/L12 summaries -> L13 accessible documentation -> L14 lossless handoff/L19; include exact provenance and no active content.
- **L14 — Lossless safe table handoff:** L13 explicit field metadata + L16 original records -> L14 inert reversible table encoding -> L20 exact round-trip; prove formula-looking, leading-zero and empty values preserved, no active formulas or links.
- **L15 — Nested record path audit:** L16 accepted flat source plus separate bounded nested synthetic inputs -> L15 path audit -> L01 shape report; typed path segments, no flattening collisions; never silently coerce.
- **L16 — JSONL quarantine receipt:** Raw authorized/synthetic UTF-8 bytes -> L16 strict line quarantine -> L01/L02/L04, accepted records carry line indexes/digests; rejected bytes not echoed or discarded in source custody.
- **L17 — Provenance graph audit:** L02/L04/L05 evidence -> L17 DAG -> L18/L20; pin source and exact diagnostics, prove cycles and missing ancestors refuse.
- **L18 — Source claim reconciliation:** L04 known-as-of selection + L08 mapping + L17 lineage -> L18 comparable vs mismatched source claims -> L19/L20; no comparability inferred from similar units or catalog count.
- **L19 — Coverage accessibility export:** L03/L06/L09/L10/L12/L18 structured results -> L19 accessible static report -> L20 semantic readback; preserve status text, no network/script, escape all input.
- **L20 — Data handoff acceptance:** L01–L19 exact reviewed artifacts -> L20 clean extraction/replay of fixed allowlisted Lattice E01 workflow; independently verify input/output digests, conservation, source pins, limitations; no general execution or registry mutation.

## Exact components accepted for local E01 replay
- L01 PR #72, `98a97504ab44ea870cab105a3a30c11ebfcda5c0` module SHA `ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9`, 13 tests.
- L02 PR #85, `80b0088c35e513afe954e67d6128166978a4cbab` module SHA `b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347`, 15 tests.
- L04 PR #84, `c0b8109a26f46ca8b4b22e664341c61ee11f67a5` module SHA `aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0`, 12 tests.
- L16 PR #83, `514a07d5840369a93833ef13718bd85e3b8c5737` module SHA `7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0`, 13 tests.

Source ZIP contains the exact four modules and E01, independently replayable even before these PRs merge. For repo-native integration, shared lead must land reviewed dependencies first, validate source SHA pins on the actual joined checkout and rerun E01 tests. Current main may not have dependency modules. Do not copy the modules to competing paths or merge E01 alone as though it were live; no live route, deployment or integration has been verified.
