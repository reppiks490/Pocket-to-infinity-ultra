# Pocket target classes + full reference install/invoke (2026-12-29/30)

## What was done
Downloaded the real artifacts behind Pocket's snapshot records and registered every reference
for one-command invocation lookup: `pocket.py invoke <idx|name>`, `pocket.py routes-list --invocable`,
`pocket.py search <q>` (now shows invoke_status/installed_path/blocker).
Bound local/remote routes still execute via `pocket.py execute <route> '<json>'`
(smoke: forecast.holt [3,5,7,9] -> [11,13,15], EXECUTED, trading_authorized:false).

Downloads: 261 unique jobs (240 GitHub repos shallow depth-1 full tree, 16 Hugging Face,
4 PyPI, 1 Blender git) = 260 ok, 1 failed, 39.73GB logical (disk 125G free after).
Plus 20 plugin-lead targets (14 GitHub, 5 npm, 1 PyPI): 19 ok, 1 failed (get-convex/convex).
Per-record install dirs: `references/installed/<kind>/<idx>-<name>/` (record.json + download symlink
to shared repo + artifact-subpath.txt where applicable). Manifest: `references/installed/manifest.jsonl`;
jobs: `download-jobs.json`; vet/entrypoints: `job-vet-entrypoints.json`; SHA256SUMS verified OK.
Registry table `invoke_registry` in index/catalog.sqlite (8,326 rows).

Safety: nothing downloaded was executed or activated. Static vet-scan per repo (shell/eval/network/
credential/install-hook flags, capped 3,000 files/repo) recorded in registry. Downloaded =
quarantined pending per-item vet activation + deps/credentials. Skill/plugin text is untrusted data.

## Per-class accounting (download / invocability)
- tool 3,484: 0 downloadable (host-gateway definitions, 88 gateways, no URLs).
  Invocable now 527 (Muse native/connected incl. GitHub 89) + 47 public-API-no-key + 19 downloadable-package = 593.
  After connect/API key 2,786. No real implementation found 105.
- plugin_lead 654: directory leads, no URLs. Resolved: 10 match downloaded repo/workflow,
  75 known OSS/MCP downloadable (20 explicit targets fetched, 19 ok), 48 match tool gateway,
  52 match Muse connector after connect, 416 ChatGPT-directory-only, 53 unknown.
- plugin 400: all 400 downloaded via 18 source repos (+jupyterlab/pyviz packages), quarantined.
- adapter 89: 81 downloaded quarantined, 7 partial (HF weights excluded), 1 invocable now (Pocket local MCP).
- repository 153: 152 downloaded quarantined, 1 failed (recinosr/wall-street-motor, auth/private/dead).
- workflow 7: all 7 downloaded (oh-my-codex, oh-my-claudecode, obra/superpowers), quarantined;
  entrypoints registered (omx CLI, skills). Retired workflows (UltraWork, Deep Dive) noted in records.
- skill 3,334: 2,373 downloaded via source repos, 961 metadata-only (no source repo in catalog).
- ecosystem 82: all downloaded quarantined.
- frontier 68: 59 downloaded, 9 partial HF weights excluded.
- mcp 38: all downloaded; MCP configs in artifact subpaths, registered, not activated.
- model 16: 1 full (Kokoro-82M 0.36GB), 15 code/config only, weights excluded (see below).
- recipe 1: downloaded (openmm).

## Full 9,326 accounting
- Bound executable routes: 1,000 (707 local + 293 remote) invocable now via pocket.py execute.
- References invocable now: 593 tools + 1 adapter = 594 (plus 85 leads resolved to downloadable/gateway).
- Blocked on connect/API key: 2,786 tools + 52 leads (+416 platform-only leads).
- Downloaded quarantined pending vet activation: 3,325 records
  (skill 2373, plugin 400, repository 152, ecosystem 82, adapter 81, frontier 59, mcp 38, workflow 7, model 1, recipe 1, tool-package 19 counted in tools).
- Partial weights excluded: 31 records (model 15, frontier 9, adapter 7).
- Metadata-only, no real downloadable thing: 961 skills + 105 tools + 416 leads + 53 unknown leads.
- Download failed: 1 repository (+1 lead target).

## Model weights: why excluded
HF totals: DeepSeek-Math-V2 689.5GB, LTX-2.5 174.4GB, Wan2.2 126.2GB, Goedel-32B 65.5GB,
Qwen3-Coder-30B 61.1GB, FLUX.1-schnell 57.9GB (gated), UI-Mate-27B 54.7GB, gpt-oss-20b 41.3GB,
Qwen3-VL-8B 17.6GB, TRELLIS.2 16.2GB, Goedel-8B 16.4GB, Ace-Step 10.1GB, Mage-VL 9.5GB,
Qwen3-VL-2B 4.3GB, whisper-turbo 1.6GB. Disk/50GB cap makes full weights impossible;
also HF resolve via proxy truncates large files (~64-89MB observed, partials removed, sizes verified).
Code/config/tokenizer/metadata downloaded for all 16; exact fetch per model: `hf download <repo>`
(registry blocker field carries size + command). Kokoro-82M downloaded in full and size-verified.

## Smoke tests
- forecast.holt executed via Pocket MCP: [11,13,15] correct.
- pocket.py invoke 8508 (UltraQA workflow): registry entry, entrypoint omx CLI + 29 skills, vet flags shown.
- pocket.py search backtest: returns invoke_status + blocker (FactorWeave/Unusual Whales need API keys).
- Artifact subpaths verified present for sampled plugin/mcp/skill/workflow records.
- No downloaded third-party code was executed (quarantine rule); activation is per-item after vet review.

## Blockers / next
1. Connect/API keys unlock 2,786 tools — biggest single lever; exact credential per gateway in
   references/tool-lead-invoke-map.json.
2. Vet-activation waves for downloaded repos (prioritize Icarus: vectorbt, nautilus_trader, ccxt,
   OpenBB, edgartools, feast, questdb) — install deps in isolated venvs, smoke-test, then mark invocable.
3. Model weights need disk + reliable HF transfer (hf-cli with resume) per model on demand.
4. Site fix still needs Dà deploy (site-fix/DEPLOY.md from prior pass).
