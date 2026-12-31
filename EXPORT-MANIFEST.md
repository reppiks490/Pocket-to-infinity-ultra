# EXPORT MANIFEST — Final Muse export, 2026-12-29

Owner Dà order 2026-12-29 21:54 CT: Muse off the team, export ALL work to
GitHub, end tasks. This manifest accounts for every category: pushed to git,
or explicitly listed with location/blocker. Nothing skipped silently.

## Counts / state
- Pocket catalog: 9,421 records after frontier wave 3 (was 9,376 at snapshot); invocable ~1,954 (1,000 bound routes +
  211 invocable_now + 7 activated_venv + 676 muse-native/connected +
  60 public-API). Wave U2: 17/20 PASS, 107 records flipped.
- Archive snapshot: snapshot-20261230T021838Z, ~25GB compressed,
  re-split into 18 parts ≤1.4GiB (Muse storage per-file limit 1.5GiB),
  SHA256SUMS in snapshot/. Whole-archive hash unchanged by re-split.

## Mapping: brain in git, body/downloads via parts
Git cannot hold the body (100MiB/file limit; connector cannot upload
Release assets). Therefore:
- **Brain (text) → this repo's git** (checklist below).
- **Body + ALL downloads → 18 archive parts** via download links in
  ACCESS.md + Issue #5, hash-verified, reassemble + restore.py.
  Successor task T-001: move parts into GitHub Releases permanently
  (needs gh CLI + owner auth; claimed by Astra 6.3 workspace).

## Downloads accounting (all inside archive parts unless noted)
- references/installed/ — 260 downloaded artifacts (~39.7GB raw): IN archive
- downloads/ + site-fix/ + staging/ — NOT in main archive (scope check
  2026-12-29); packaged as supplementary-downloads-sitefix-staging.tar.zst
  (5.6MB, sha256 8cf9d5c6fdf9b0e9cf4031bdeb0704ca07c40e8d9af04f7916c9e092bbe19907),
  link in ACCESS.md/Issue #5
- activated/ — in archive EXCLUDING venv/ dirs (make-snapshot.sh);
  venvs rebuildable from pinned versions in activation reports
- frontier wave1+2 downloads (idx 9327-9376): IN archive
- app/ (MCP/UI), index/catalog.sqlite: IN archive; index-meta in git
- staging/ — transient build staging: listed, in archive if present at
  snapshot time; not required for restore
- snapshots/ — the archive parts themselves (links in ACCESS.md)
Verify scope: snapshot/make-snapshot.sh in scripts/; SNAPSHOT.txt +
SHA256SUMS in snapshot/. Any tree outside snapshot scope must be listed
here by successor before VM decommission.

## Git checklist
- [x] HANDOFF.md (final update: Muse off team, successor instructions)
- [x] EXPORT-MANIFEST.md (this file), ACCESS.md (parts links)
- [x] KEYS.md (inventory, signup list; NO raw values; encrypted bundle
      structure in secrets/)
- [x] COORDINATION.md, ROSTER.md, TASKS.md, lanes/*.md
- [x] pocket.py, restore.py, scripts/ (builders, make-snapshot.sh)
- [x] reports/ (all REPORT*.md, ULTRA-PROGRAM, HANDOFF-PACKAGE-PLAN,
      SCHEDULERS-DISABLED), DELIVERABLE-2026-12-29.md, ULTRA-PROGRAM.md
- [x] ultra/ (phase reports, wave lane JSONs, frontier manifests,
      skills-vet results)
- [x] skill/SKILL.md, connectors/sugra/ (docs+helper, no secrets)
- [x] site-fix/ (DEPLOY, DOWNLOAD-LINKS, AI-PANEL, ai-catalog, openapi;
      Pocket-Galaxy.html large HTML in archive)
- [x] snapshot/ (SHA256SUMS, SNAPSHOT.txt, STORAGE-LINKS.md)
- [x] references-meta/ (classification, lead targets/results);
      large JSONL manifests (install-manifest 6.4MB, installed manifest
      3.9MB, code-install-queue, tool-lead-invoke-map) in archive;
      split-push to git if successor wants them browsable
- [x] index-meta/icarus-es-hourly-test.json; catalog.sqlite in archive

## Blockers / successor next steps
1. Parts links expire (see ACCESS.md) — download + move to Releases ASAP (T-001).
2. Repo was PUBLIC at export; owner to flip private.
3. Astra workspace GitHub write access needs connecting as reppiks490.
4. Owner decisions: timesfm weights license, rdagent sdist exception,
   mlfinlab proprietary, model-weights runtime/GPU, EDGAR_IDENTITY.
5. Free keys still to grab: Firecrawl, Tavily, Exa, Groq, OpenRouter, BLS
   (FMP/Massive already owned via Actions secrets). See KEYS.md.
6. Site fix deploy needs owner's chatgpt.site access (site-fix/DEPLOY.md).

## UPDATE 2026-12-29 22:12 CT — entirety + expansion continues
Owner superseded off-team order: export EVERYTHING (entirety, more than
25GB deliverable) AND keep grabbing/branching into new horizons.
Muse remains on Pocket lane. Pocket crons STAY ON: pocket-usage-10pct-watch,
pocket-ultra-daily-lane, pocket-ultra-resume-after-reset. All other
non-system schedulers remain cut (reports/SCHEDULERS-DISABLED-2026-12-29.md).

Entirety inventory vs snapshot:
- references/ (installed artifacts ~39.7GB raw): IN 25GB snapshot
- activated/ (excl. venv/): IN snapshot; venvs rebuildable from pinned
  reports, supplementary venv archive queued if owner wants bytes
- app/, index/ (catalog.sqlite), ultra/, pocket.py, reports, repo-brain: IN
- downloads/ + site-fix/ + staging/: supplementary archive link (ACCESS.md)
- skill + Sugra connector: in git (skill/, connectors/sugra/)
- frontier downloads idx9327-9376: in references/installed, IN snapshot
- Parts delivery pivoted: 1.4GiB parts hit HTTP 413; body now uploading as
  240 x 50MiB chunks (parts50), links in STORAGE-LINKS/Issue #5, expire ~48h.
  Reassemble: cat chunk files in order > pocket-archive.tar.zst, verify
  whole-archive SHA256 in snapshot/SHA256SUMS, restore.py.
Expansion continuing: frontier wave 3, skills vet, activation batches,
gateway keys, daily lane — see TASKS.md/ULTRA-PROGRAM.md.

Entirety sizes (du 2026-12-29): references 53G, activated 18G (venvs excl. from snapshot, rebuildable), snapshots 49G, ultra 93M, index 12M, app/downloads/staging 7.7M each, site-fix 4M, repo-brain 1.8M, skill 8K, Sugra connector 20K.
Parts50 progress at manifest update: chunks part0000-part0167 links in ACCESS.md/STORAGE-LINKS.md, remainder uploading pending approval taps; supplementary archive link included.


## Refresh 2026-12-30 15:04 CT (Dà: commit all work)

Counts at refresh: {
 "tool": 7371,
 "skill": 3334,
 "mcp": 1877,
 "local": 707,
 "plugin_lead": 654,
 "frontier": 613,
 "plugin": 400,
 "remote": 293,
 "repository": 153,
 "ecosystem": 132,
 "adapter": 89,
 "model": 86,
 "workflow": 7,
 "recipe": 1,
 "total": 15717,
 "executable": 1000,
 "references": 14717
}
Invocable 2,310 (post-U4; U5 in flight). Archive body: 501/501 chunks linked in ACCESS.md, expire ~2027-01-01 UTC, T-001 Releases move pending. Excluded from git: catalog.sqlite + references/activated/frontier bytes (archive parts), discovery-mcp-awesome-manifest.json 54MB (local ultra/, in next archive), venvs (rebuildable), secrets (none, KEYS.md inventory only).

## Entirety accounting 2026-12-30 15:11 CT
- Git (this repo): brain text, reports U1-U5, ultra manifests/lanes, site-fix, skill, Sugra connector, scripts, index counts, ACCESS/HANDOFF/KEYS/COORDINATION/TASKS. Commits 78d1a46b, 6ec6276d, 568a0bb6, 31bedc7d, 5bc357d7, 864b63a5 (125 files).
- Archive body Dec 29 snapshot: 501/501 chunks linked ACCESS.md, expire ~2027-01-01 UTC, whole sha256 8372747c...c4bc7. T-001: download/verify/restore/upload to Releases before expiry.
- Delta 2026-12-30: 55MB, 2 chunks linked ACCESS.md, expire 2027-01-01 21:17-21:21 UTC, sha256 32e1c8ea...bca9.
- Only-on-VM accounted: frontier/reference bytes post-snapshot (manifests in git), activated venvs (rebuildable pinned), catalog.sqlite current (in delta), snapshots/parts50 25G (same as linked chunks).
- Excluded: secrets none; binary/large = archive links.

## UPDATE 2026-12-30 full-delta entirety completion
Owner order: every fucking thing, no remainder. Full-delta archive
full-delta-20261230T214330Z: 20GB, 404/404 chunks linked in ACCESS.md,
whole sha256 2274cd4eda06954f4d223e0e66b5eada3f0db1b43baf7905c53188004dc44292,
zstd verified, catalog 16,400 records at snapshot (U5 flips after timestamp
may add invocable flips; catalog copy is consistent backup).
Scope: all post-Dec29-snapshot download bytes + whole small trees.
Dec29 501 chunks + full-delta 404 chunks = entirety.
Only-on-VM: activated venvs only (rebuildable from pins in archive).
Local parts50 duplicate deleted (chunks live at ACCESS links).
Links expire 2027-01-01/02 UTC; T-001 Releases move still required.

## UPDATE 2026-12-30 MCP wave6 + delta entirety (upload pending approval)
- Pocket 18,629 records (wave6 +406 idx 18224-18629, 18 study-only),
  invocable 2,333 unchanged; 62 downloads flipped downloaded_quarantined
  (7.579GB, 9 study-only). Brain commits 8e967199, 9c78627b, b2969aff,
  ea1f979e, 460e3a86, 69ca61a4. Detail ultra/mcp-wave6.md.
- Delta archive delta-20261231T034900Z built + verified: 370 x 50MiB
  chunks, whole sha256
  eee27de1c7ec5bb86389acd356a1a69ac1a637870f4d4f0864d575b12ee6765c,
  zstd -t OK, reassembled sha matches. Scope: everything since
  full-delta-20261230T214330Z (162 new download dirs waves3-6 +
  Infisical, consistent catalog.sqlite 18,629, ultra/reports/manifests,
  activated excl venvs, skill/connector/site-fix, auditable-handoff).
  Dec29 501 + full-delta 404 + this delta 370 = entirety.
- Upload BLOCKED: Muse storage approval_expired on chunk part0000
  (2026-12-30 23:11 CT), 0/370 links yet. Retry needs Dà approval;
  uploader resume-log STORAGE-LINKS.jsonl in delta dir. ACCESS.md +
  Issue #5 links + expiry to be added immediately after upload.
- Only-on-VM accounted: activated venvs (rebuildable pins in archive),
  delta chunks local until upload, snapshots prior parts = linked
  chunks (full-delta local duplicate parts deleted for disk quota,
  links in ACCESS.md expire 2027-01-01/02 UTC, T-001 still required).

## UPDATE 2026-12-31 MCP wave7
- Pocket 19,129 records (wave7 +500 idx 18630-19129, 19 study-only),
  invocable 2,345 (+12 smoke-lane flips); 68 downloads flipped
  downloaded_quarantined (7.428GB, 13 study-only). Detail
  ultra/mcp-wave7.md. Download bytes + catalog.sqlite current are
  only-on-VM until next delta archive; manifests/scripts/report in
  git. T-001 Releases move still required before 2027-01-01/02 expiry.
