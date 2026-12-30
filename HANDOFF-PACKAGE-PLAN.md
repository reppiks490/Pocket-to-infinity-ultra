# Pocket / ULTRA Handoff Package Plan

Status: DECIDED by Dà 2026-12-29 — "Do the damn GitHub releases option then...just make
sure nothing is lost or get fucked up" (no money for B2/other storage). Final design:
private GitHub repo under reppiks490 = brain (built code/registry/reports/HANDOFF/manifest/
restore script) + full artifact archive split into <2GiB parts as release assets in same
repo. One personal access point, no ChatGPT, $0. Execution waits for waves to land at a
stopping point + Dà's repo-creation approval tap. Plan below is execution-ready.
**TOP REQUIREMENT: loss-proofing — nothing lost, nothing fucked up.**
Requirement (Dà, 2026-12-29): at a substantial stopping point, everything built/finished in one
downloadable place he can access personally WITHOUT ChatGPT, including the entire ~39.7GB
(growing) downloaded artifact set needed for full invocation, plus handoff of entirety of work
done, why, and what's left.

## Inventory (2026-12-29 ~19:47 CT, waves still running — sizes will grow)

Total `~/workspace/pocket-to-infinity/`: **44GB** (du). Disk free 123GB.

| Component | What | Size |
|---|---|---|
| `references/installed/` | Real downloaded artifacts: 260/261 jobs (240 GitHub repos, 16 HF, 4 PyPI, 1 Blender) + per-record dirs for all 8,326 references, manifest.jsonl (8,326 lines), SHA256SUMS | bulk of 39.7GB |
| `activated/` | Isolated venvs, wave 1 + ULTRA U1 in progress (17 dirs seen: vectorbt, nautilus_trader, ccxt, edgartools, openbb, backtrader, databento, duckdb, hftbacktest, langgraph, mcp, openai-agents, optuna, polars, pyqlib, scikit-learn, statsforecast) | growing, part of 44GB |
| `app/` | Pocket v0.22.0 vetted app (Launch.py, MCPLaunch.py, Pocket-Galaxy.html, source/) | small (HTML ~4MB) |
| `index/catalog.sqlite` | Registry/index over 9,326 records | 9.9MB |
| `pocket.py` + build scripts | CLI (counts/search/get/routes/execute/invoke/refs), build_invoke_registry.py, install_target_classes.py, build_references_and_sitefix.py | <100KB |
| `downloads/` | galaxy.json 3.0M, pocket.zip 4.8M, descriptors | 7.7MB |
| `site-fix/` | Corrected ai-catalog/openapi/panel text/DEPLOY.md + Pocket-Galaxy.html | 4.0MB |
| `ultra/` | ULTRA queues/scripts/results (phase1 queue, gateway unlocks, wave-u1 results) | small |
| Reports | REPORT.md, REPORT-REFERENCES-AND-SITEFIX.md, REPORT-TARGET-CLASSES.md, REPORT-ACTIVATION-WAVE1.md (+ULTRA report pending) | <25KB |
| `~/workspace/custom-skills/pocket-to-infinity/SKILL.md` | Invoke-Pocket-first skill | 4KB |
| `~/workspace/custom-connectors/custom.sugra/` | Sugra connector doc + sugra.py helper (surrogate only) | <10KB |
| `~/workspace/proactivity/2026-12-29-pocket-unlock-map/` | Gateway unlock map | 3KB |

Counts: 9,326 catalog = 1,000 bound executable routes (707 local + 293 public reads) +
8,326 references. Invocable now: 1,000 bound + 743 references (594 + 149 Sugra flip).
Downloaded quarantined ~3,325; blocked on connects/keys ~2,637 after Sugra; metadata-only ~1,535.

## Secrets verification
- Sugra key: vault-only (custom.sugra), never in files. Scan for real key pattern
  `sugra_d1_…` across built code/docs/connector/skill: **0 files**. (Catalog `sugra_*`
  strings are tool IDs in galaxy.json/Pocket-Galaxy.html, not credentials.)
- Package rule: exclude any credential files; connector helper ships, key does not.
  On restore, Dà re-connects Sugra (or any gateway) with his own key.

## Recommendation: ONE place = private GitHub repo under reppiks490

Repo name proposal: **`reppiks490/pocket-to-infinity-ultra`** (private).
Cheeks102 ignored entirely. No ChatGPT dependency: Dà accesses via github.com / git / gh
with his own account, forever, independent of Muse.

### Why this shape (verified GitHub limits)
- Git files: warn >50MiB, block >100MiB; single push ≤2GB; repo ideally <1GB, strongly
  recommended <5GB. → Built code/docs/registry fit easily in git; 39.7GB does NOT.
- **Release assets: each file <2GiB, up to 1,000 assets/release, no total size or
  bandwidth limit.** → Full artifact archive lives as release assets in the SAME repo.
- Git LFS rejected: Free quota 10GiB storage+bandwidth — too small for 39.7GB+.
- Muse built-in file storage rejected as primary: links expire, anyone-with-link access;
  fine as a temporary mirror of the small archive, not the one place.

### Contents
**In git (small, versioned):**
- HANDOFF.md (entirety: what/why/architecture/counts/what's left/resume)
- pocket.py + build scripts, index/catalog.sqlite (9.9MB), app/ (vetted Pocket),
  site-fix/, ultra/ queues+scripts, all REPORT*.md, unlock map
- custom skill SKILL.md, custom.sugra connector (doc+helper, no key)
- references manifests (install-manifest.jsonl, installed/manifest.jsonl, SHA256SUMS,
  classification, code-install-queue) — sources/hashes/re-fetch commands
- restore script (download parts → reassemble → verify → unpack → smoke invoke)

**In Releases (the full 39.7GB+, Dà's requirement):**
- Archive of `references/installed/` + `activated/` (venvs included as-is for full
  invocation; note venvs are machine/path-sensitive — restore script also records pinned
  deps per activated item so venvs can be rebuilt if paths break)
- Format: tar.zst (or tar.gz fallback) split into **1.9GiB parts**:
  at 39.7GB raw, compression unknown until packed (code compresses well; weights/binaries
  don't) — plan **~12–22 parts**; exact count at pack time. Each part + SHA256SUMS asset.
- Release naming: `ultra-2026-12-29` etc. **Growth: one new release per wave/stopping
  point**, old releases kept or pruned by Dà. Git side commits HANDOFF/manifest updates.

### Upload feasibility
- 39.7GB upload from VM: depends on egress speed; at 50Mbps ≈ 1.8h, 100Mbps ≈ 55min,
  500Mbps ≈ 11min (compressed size likely smaller). Parts upload in parallel/resumable
  per-asset; a failed part retries alone. Needs GitHub write approval cards (repo create,
  push, release create, asset uploads) — system-level, Dà taps.
- Third-party licenses: private repo = personal storage, not redistribution. Manifest
  records per-item license where known (only 263/8,326 references carry one). Keep private;
  do not make public without license audit.

### Restore (Dà, any machine, no ChatGPT/Muse needed)
1. `git clone https://github.com/reppiks490/pocket-to-infinity-ultra`
2. Download release parts (browser or `gh release download`), `cat part-* > pocket.tar.zst`,
   verify `sha256sum -c SHA256SUMS`, unpack into repo dir.
3. `python3 pocket.py counts` → 9,326; `python3 pocket.py invoke <id>` smoke.
4. Re-connect gateways with own keys (Sugra first) per HANDOFF; rebuild any venv that
   breaks via pinned deps in activated manifest.

## HANDOFF.md skeleton (draft at final assembly)
1. What this is / why (snapshots → real artifacts → effortless invocation → ULTRA)
2. Architecture (catalog, registry sqlite, pocket.py, MCP bridge, quarantine→activation,
   gateway mapping, Sugra connector)
3. Counts table (9,326 accounting, per class, invocable/blocked/quarantined/metadata-only)
4. How to invoke (commands, examples, smoke results)
5. Everything done, chronologically, with report links
6. What's left / blocked (activation waves, gateway unlocks ranked, frontier, site deploy
   needs chatgpt.site, OpenBB provenance, model weights excluded + fetch commands)
7. Restore/rebuild from manifest on fresh machine; secrets note; license note
8. Resume instructions for a future agent (invoke Pocket first, guardrails: no live trading,
   quarantined until vetted+smoke, reppiks490 only)

## Loss-proofing protocol (top requirement)

### Snapshot consistency
- Archive ONLY at a substantial stopping point: activation wave 1 + ULTRA coordinator
  finished or explicitly paused, no process mid-write into `references/`/`activated/`/`index/`.
- Before packing: quiesce check (no running pocket/ultra writers), sqlite registry
  checkpointed/closed cleanly, record exact snapshot timestamp (CT+UTC) + frozen counts
  (catalog, invocable, quarantined, blocked, metadata-only, GB) in HANDOFF.md and in
  release notes. Counts in HANDOFF must match `pocket.py counts` at snapshot.
- Local originals are NOT deleted after upload. VM copy remains until Dà confirms restore
  works; deletion only on Dà's explicit word.

### Hash chain (three levels)
1. Per-artifact: existing manifest hashes (installed/manifest.jsonl, SHA256SUMS) ship in git.
2. Whole-archive: SHA-256 of the single tar.zst before splitting, recorded in HANDOFF,
   release notes, and `SHA256SUMS` asset.
3. Per-part: SHA-256 of every 1.9GiB part in `SHA256SUMS` asset + git-side copy.
Any mismatch at any level = stop, re-fetch/re-pack that piece, never unpack suspect bytes.

### Part count at current size
Archive scope `references/installed/` + `activated/` ≈ 43GB raw (44GB total minus small
git-side files). Parts of 1.9GiB: **24 parts uncompressed worst case**; tar.zst compression
of mostly-code trees typically cuts this materially (plan 12–24, exact count fixed at pack
time and recorded in HANDOFF/release notes before upload begins).

### Upload order + resume
1. Create private repo `reppiks490/pocket-to-infinity-ultra` (Dà approval tap).
2. Push git side first (brain: HANDOFF, code, registry, manifests, restore script) —
   small, fast, proves repo/access before bulk moves.
3. Create release `ultra-YYYY-MM-DD` as DRAFT; upload parts in order part-000…part-NNN,
   then SHA256SUMS last. Draft = invisible/incomplete until verified.
4. Resume: track uploaded assets via API list; on interruption, compare asset name+size+
   digest vs local SHA256SUMS, upload only missing/mismatched parts. Never re-upload
   verified parts; never publish draft until all parts verified.
5. Verify after upload: for every asset, API-reported size (and digest where API exposes
   it) must match local; re-download at least first+last part (or all if bandwidth allows)
   and hash-check. Only then publish release.
6. Post-publish: fresh clone test + restore-script dry run against published release;
   report repo URL, release URL, part count, hashes to Dà.

### Restore script (`restore.sh`/`restore.py`, ships in git)
- Downloads all parts (gh CLI or plain HTTPS with Dà's auth), reassembles in order,
  verifies per-part SHA-256, then whole-archive SHA-256 — **before unpacking anything**.
- Unpacks into repo dir, verifies registry: `pocket.py counts` equals HANDOFF frozen
  counts, smoke `pocket.py invoke` on a bound route + one activated item.
- Fails closed with exact part/hash named on any mismatch; resumable downloads.
- Storage-agnostic manifest: parts listed by name/size/hash only, no GitHub-specific
  fields required — body can migrate to B2/S3/disk later by re-hosting same parts.

### Secrets (verify, counts only, never values)
- Pre-pack grep over git-side tree + archive file list for key patterns (`sugra_d1_…`,
  generic api-key/token/private-key patterns, .env/credentials files): must be 0.
  Last check 2026-12-29: 0 real-key files in built code/docs/connector/skill.
- Sugra key vault-only, never in repo/archive; Dà re-connects on restore.
- Private repo only. Third-party artifacts = personal storage, not redistribution;
  manifest carries per-item license where known.

## Final assembly checklist (at stopping point)
- [ ] Stopping point reached; quiesce writers; snapshot timestamp + frozen counts in HANDOFF
- [ ] Secret scan (key patterns, .env, credentials) over git tree + archive list — must be 0
- [ ] Pack tar.zst, whole-archive SHA-256, split 1.9GiB, per-part SHA256SUMS, exact part count
- [ ] Dà approval tap: create private repo `reppiks490/pocket-to-infinity-ultra`
- [ ] Push git side first; draft release; upload parts in order, SHA256SUMS last
- [ ] Verify every asset size/digest via API; re-download hash check; publish only when clean
- [ ] Fresh clone + restore dry run; counts match HANDOFF; smoke invoke passes
- [ ] Report repo URL + release URL + part count + hashes + restore steps to Dà
- [ ] Keep VM originals until Dà confirms restore; delete only on his explicit word
