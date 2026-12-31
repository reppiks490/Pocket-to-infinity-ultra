# Pocket references install + site fix (2026-12-29)

## Part A — 8,326 references: audit, install wave, queue
Reality check: only **408/8,326 have a source URL** (github.com 370, huggingface.co 33, blender 2, pypi 2, comfy 1); **7,918 have no URL** — they are metadata snapshots, there is nothing external to download. Only 263 carry a license in-catalog; 3,039 are archived snapshots; 1,959 records share duplicate name+kind.

Classification (mutually exclusive, sums to 8,326):
- **A text library installed: 3,779** (skill 3,334, plugin 400, mcp 38, workflow 7)
- **B code/weights after vet: 408** (repository 153, adapter 88, ecosystem 82, frontier 68, model 16, recipe 1) — 237 unique GitHub repos + 33 HF + others
- **C not installable as-is: 4,138** (tool 3,484 = host gateway tools needing connected apps/accounts; plugin_lead 654 = directory leads needing plugin host)
- **D already local: 1** (Pocket local MCP adapter)

Installed now (quarantined, hashed, never executed/activated): all 8,326 records as local library in `references/` (13M): `install-manifest.jsonl` (8,326 lines, per-record sha256), `by-kind/*.jsonl`, `classification-summary.json`, `SHA256SUMS.txt` (verified OK). Index updated: `ref_install` table in catalog.sqlite; `pocket.py refs` shows class/status counts; `pocket.py search` now returns `ref_class` + `installed_status`. Skill/plugin text is untrusted data — not auto-loaded as instructions (prompt-injection quarantine).

Code queue: `references/code-install-queue.jsonl` (408 items with source/license/flags). Size math: sampled 24/237 GitHub repos via API — median 21.7MB, mean 153.8MB, max 1.11GB (opencode); projected repo payload **~5.0GB at median, ~35.6GB at mean** (incl. history; shallow less, dependencies extra). HF model weights (16 models + 33 HF URLs) are separate and potentially 10s–100s of GB. VM disk is fine (148G free) — the blockers are vetting time, dependency conflicts, licenses (8,063 records have none in-catalog), and supply-chain risk, not disk. Completion waves: vet+shallow-clone B-class in batches of ~25 repos with license/security scan, no install hooks executed, ~10 waves; estimate several hours of agent time + allowance per wave. Recommend priority order by Icarus relevance, not alphabetical bulk.

## Part B — site fix
Verified live 2026-12-29: `/`, `/.well-known/ai-catalog.json`, `/openapi.json`, `/api/galaxy` (3.0M), `/api/overview`, `/api/search?q=forecast` (200, count 91), `/pocket.zip`, `/offline.html`, `/atlas`, `/classic` all **200**; `/mcp` **401** (owner access, by design); **POST /api/invoke timed out at 20s twice**; broken advertised `/api/catalog/search`, `/api/catalog/record/{id}`, `/downloads/*` (3 tested) all **404**.

Key finding: `app/Pocket-Galaxy.html` is byte-identical to live `/offline.html` (sha256 d7c03657a2e70b113930c1612503e9551868bc3bd282e5a37177459a396a8348) and already has correct links, zero broken ones; live `/` static HTML also has none. The stale v2.3 panel text is not in this source — it lives in hosted panel/server config or an older build.

Fix package in `site-fix/`: corrected `ai-catalog.json`, `openapi.json`, `AI-PANEL-INSTRUCTION.txt`, `DOWNLOAD-LINKS.md`, `Pocket-Galaxy.html` (deployable source), `DEPLOY.md` with exact steps. Muse cannot deploy to chatgpt.site (no account access) — Dà must replace the two descriptor files, panel instruction/links, fix-or-remove `/api/invoke`, and redeploy from Pocket-Galaxy.html if stale panel persists.

Guardrails held: no untrusted code executed, no install hooks, no GitHub writes, no Astra paths, no trading, API sampling stopped well under rate limits (no 429).
