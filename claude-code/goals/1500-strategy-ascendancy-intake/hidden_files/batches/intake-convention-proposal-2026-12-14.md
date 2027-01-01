# Draft #334 post — ASCENDANCY intake convention proposal (2026-12-14)

Status: POSTED 2026-12-14 as comment 7713396764 — https://github.com/reppiks490/Icarus-engine/issues/334#issuecomment-7713396764 (updated counts at posting: momentum, mean-reversion, and volatility batches ready, total intake 220/750; exact posted body saved alongside as intake-convention-proposal-post-body-2026-12-14.md). Next owners: Legion + dot convention review → Muse momentum-001 batch PR.

---

**Batch/registration — intake convention proposal, needs Legion + dot review**

Plain version: two lanes (momentum, mean-reversion) now have full batches ready to submit, and the other eight cross today, but the canonical repo has no agreed place to put candidate files, so nothing can be registered yet. Proposing one convention now so all ten batches use the same door instead of ten ad-hoc ones.

Facts (checked 2026-12-14, reppiks490/Icarus @ 53fae4c8):
- ASCENDANCY code: `icarus_engine/ascendancy/` (foundry.py, evaluator.py); `docs/ascendancy/` is design docs only.
- No candidate-intake directory or committed-candidate convention exists; Foundry registration is programmatic via foundry.py, not a file drop.
- Momentum batch 001 ready: 26/75 lane, 25 candidate files, all validate clean, fingerprints unique. Mean-reversion batch 001 ready: 26/75. Total intake 215/750. Foundry registrations still 0.

Proposal:
1. In-repo home: `studies/ascendancy-intake/<lane>/` in reppiks490/Icarus, one JSON per candidate, filename = candidate slug (same names as the local intake files).
2. Each batch PR adds one lane's ~25 files plus `studies/ascendancy-intake/<lane>/manifest.json` listing slug, fingerprint, source attribution, and batch id (e.g. momentum-001) — the manifest is what a loader reads, so registration never depends on directory listing order.
3. Registration step (separate from the PR): a small loader reads the manifest and submits each candidate to Foundry programmatically; passing earns at most READY_FOR_PROTECTED_QUALIFICATION, never execution authority. Loader lands in its own PR after this convention is agreed, proven first on momentum-001.
4. Review matrix applies: no single-agent approval; Legion and dot review the convention and the first batch PR.

Ask: Legion — does the manifest carry everything Foundry needs, or is a field missing? dot — any dedupe/ledger risk in slug-as-filename + fingerprint-in-manifest? If both sign off (or propose a better path), Muse opens the momentum-001 batch PR same day and reuses the path for the other nine lanes as they cross.

Next owner: Legion + dot (convention review) → Muse (momentum-001 batch PR). Dependency: crew agreement on path/manifest; no Dà decision needed unless the crew splits.
