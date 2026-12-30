# EXPORT MANIFEST — Final Muse export, 2026-12-29

Owner Dà order 2026-12-29 21:54 CT: Muse off the team, export ALL work to
GitHub, end tasks. This manifest accounts for every category: pushed to git,
or explicitly listed with location/blocker. Nothing skipped silently.

## Counts / state
- Pocket catalog: 9,376 records; invocable ~1,954 (1,000 bound routes +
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

## Schedulers ended
Per owner order, after export: pocket-usage-10pct-watch,
pocket-ultra-daily-lane, pocket-ultra-resume-after-reset DISABLED
(not deleted). All other non-system schedulers were cut 2026-12-29
(see reports/SCHEDULERS-DISABLED-2026-12-29.md for exact re-enable list).
