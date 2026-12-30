# New Horizons Wave 3 — discovery + download batch (quarantined only)

Scouted 2026-12-30 CST. Method: web search (agent-framework/MCP/quant/robotics
rankings, Dec-2026) + GitHub `search_repositories` via connector (reppiks490
account), 34 topic queries across agents, quant/finance, data infra, MCP,
research, devtools, media, security (defensive), robotics, science —
**947 raw hits, 820 unique, 133 already in Pocket registry by repo URL,
13 in prior wave/frontier reports or installed frontier, 660 genuinely new
candidates** (registry 9,464 records at scout). Dedupe: registry
`index/catalog.sqlite` name+URL, wave1/wave2/frontier-wave2-4/top50 reports,
`references/installed/frontier/` dir names. Excluded on sight: leaked-system-prompt
collections, job-application bots, NSFW skills, ToS-scraping downloaders.

Scoring (100, curated over heuristic): benefit to Pocket/Icarus 40, uniqueness 20,
stars/activity 20, license openness 10, fit/size 10. Stars/license/size are live
GitHub search reads 2026-12-30. Copyleft/source-available = **study-only**.
**Nothing executed/installed/imported; registry DB NOT written** (U4 lane
parallel — parent registers). Shallow clones (`--depth 1 --no-tags
--single-branch`, LFS smudge skipped, hooks path nulled), quarantined at
`references/downloads/<owner>-<repo>/`. Head via `git ls-remote` (no git
commands inside clones). Vet = static regex occurrence counts only.

## Downloaded batch: 28/28, 1.20 GB

Disk free at report: **69G** (150G volume; parallel U4 lane also
consuming; 40G guardrail review not approached). Study-only in batch:
**ahujasid/mcp-for-blender (GPL-3.0)** — all other 27 permissive
(MIT/Apache-2.0/ISC), each with a LICENSE file present in tree. Largest:
coding-kitties/investing-algorithm-framework 443MB (GitHub size read was
59MB — actual shallow tree much bigger; noted for parent).
Agent-skill/harness repos (ponytail, planning-with-files, ARIS, CowAgent,
day-trader-skill) carry prompt/skill text — prompt-injection vet before any
activation, same as prior waves.

| # | Repo | Stars | License | Category | Score | Size MB | Why |
|---|---|---|---|---|---|---|---|
| 1 | DietrichGebert/ponytail | 222,398 | MIT | agents | 94 | 24.3 | 222k-star lazy-senior-dev agent skill: minimal-code discipline for coding agents |
| 2 | rtk-ai/rtk | 91,827 | Apache-2.0 | devtools | 93 | 20.7 | CLI proxy cutting LLM token use 60-90% on dev commands; single Rust binary |
| 3 | zhayujie/CowAgent | 48,614 | MIT | agents | 92 | 36.7 | Personal AI assistant + agent harness: planning, tools, skills, self-evolution |
| 4 | Mintplex-Labs/anything-llm | 69,796 | MIT | data-infra | 91 | 33.2 | All-in-one local LLM/RAG workspace; own-your-intelligence stack |
| 5 | VectifyAI/PageIndex | 41,446 | MIT | data-infra | 90 | 67.5 | Vectorless reasoning-based document index RAG (no embeddings) |
| 6 | DayuanJiang/next-ai-draw-io | 37,768 | Apache-2.0 | mcp | 90 | 18.2 | Chat-to-diagram draw.io web/desktop + MCP server |
| 7 | wanshuiyin/Auto-claude-code-research-in-sleep | 21,515 | MIT | mcp | 89 | 66.6 | ARIS: markdown-only autonomous ML research skills + MCP bridges |
| 8 | Jakeschincariol/day-trader-skill | 13,857 | MIT | quant | 89 | 1.6 | 11 day-trading skills: chart scans, news timing, entries (Icarus-adjacent) |
| 9 | NVIDIA/SkillSpector | 31,222 | Apache-2.0 | security | 89 | 18.1 | Security scanner for AI agent skills: malicious-pattern detection (defensive) |
| 10 | Mathieu2301/TickWire | 6,200 | ISC | quant | 88 | 1.7 | TS market-data toolkit: official sources, local indicators, backtesting |
| 11 | google/tf-quant-finance | 5,725 | Apache-2.0 | quant | 88 | 20.4 | Google high-performance quant finance library (pricing/risk math) |
| 12 | StarTrail-org/LEANN | 13,880 | MIT | data-infra | 88 | 44.8 | MLsys26 best-paper low-storage RAG index (97% storage cut claim) |
| 13 | OthmanAdi/planning-with-files | 28,880 | MIT | agents | 88 | 66.5 | Markdown planning skill: resumable agent work across sessions |
| 14 | OpenBMB/VoxCPM | 46,438 | Apache-2.0 | media | 88 | 10.1 | Tokenizer-free multilingual TTS + voice design |
| 15 | 51bodila/quant-trading-math | 4,213 | MIT | quant | 87 | 2.8 | 148 tested quant-math functions: sizing, risk, microstructure formulas |
| 16 | coding-kitties/investing-algorithm-framework | 2,320 | Apache-2.0 | quant | 87 | 443.4 | Full quant framework: develop, backtest, deploy trading algorithms |
| 17 | HelixDB/helix-db | 6,416 | Apache-2.0 | data-infra | 87 | 62.5 | Rust OLTP graph DB with native vector + full-text search |
| 18 | EverMind-AI/EverOS | 14,237 | Apache-2.0 | agents | 87 | 22.4 | Local-first shared markdown memory across all AI agents |
| 19 | microsoft/agent-governance-toolkit | 6,877 | MIT | agents | 87 | 75.0 | Agent governance: policy, zero-trust identity, sandboxing (defensive) |
| 20 | OpenRLHF/OpenRLHF | 10,249 | Apache-2.0 | research | 87 | 1.7 | Scalable agentic RL framework on Ray (PPO/DAPO/GRPO) |
| 21 | YichengYang-Ethan/oracle3-prediction-market-agent | 655 | Apache-2.0 | quant | 86 | 8.0 | Prediction-market trading engine + MCP; fee-adjusted no-arb detection |
| 22 | ast-grep/ast-grep | 17,277 | MIT | security | 86 | 4.0 | Rust structural code search/lint/rewrite (AST, not regex) |
| 23 | pydantic/monty | 10,518 | MIT | security | 86 | 30.4 | Secure Rust Python sandbox for AI-written code (defensive) |
| 24 | tracel-ai/burn | 16,530 | Apache-2.0 | science | 86 | 40.5 | Next-gen Rust tensor/DL framework, backend-flexible |
| 25 | k2-fsa/sherpa-onnx | 17,028 | Apache-2.0 | media | 85 | 44.9 | Offline speech: STT/TTS/diarization/enhancement on ONNX, runs anywhere |
| 26 | ahujasid/mcp-for-blender | 42,612 | GPL-3.0 **study-only** | mcp | 85 | 5.5 | Blender control via MCP for any LLM (GPL-3.0 study-only) |
| 27 | firecrawl/firecrawl-mcp-server | 8,175 | MIT | mcp | 85 | 9.3 | Official Firecrawl MCP: search/scrape/interact for agents |
| 28 | dora-rs/dora | 4,156 | Apache-2.0 | robotics | 84 | 22.0 | Dataflow-oriented robotics middleware (Rust/Python) |

## Top-50 deferred (22) — next queue

Deferred = batch cap (28) / size / GPU, not rejection. All deduped-new vs registry.

| Repo | Stars | License | Category | Score | GH size MB | Why / defer reason |
|---|---|---|---|---|---|---|
| wshobson/agents | 44,277 | MIT | agents | 88 | 7 | Marketplace of plugins/agents/skills for Claude Code/Codex/Cursor — batch cap, next wave |
| labmlai/annotated_deep_learning_paper_implementations | 67,868 | MIT | research | 88 | 152 | 60+ annotated DL paper implementations with side-by-side notes — 152MB, next batch |
| tradermonty/claude-trading-skills | 11,456 | MIT | quant | 87 | 102 | Equity/trader Claude skills: market analysis, charting, macro — 102MB skills bundle, vet-heavy |
| google/elephant-goldfish-model | 28,710 | Apache-2.0 | agents | 87 | 14 | Plugin for designing/reviewing software with agents — batch cap, next wave |
| bilibili/GPT-SoVITS | 65,698 | MIT | media | 87 | 14 | Few-shot voice cloning TTS from 1 minute of audio (GPU for training) — GPU training |
| apify/apify-mcp-server | 23,178 | MIT | mcp | 86 | 13 | Apify MCP: social/search/maps data extraction for agents — batch cap, next wave |
| neuml/txtai | 13,921 | Apache-2.0 | data-infra | 86 | 66 | All-in-one semantic search + LLM orchestration framework — batch cap, next wave |
| microsoft/FreeHand | 15,351 | MIT | agents | 86 | 14 | Agent-harness research: preset workflows vs weaker models — batch cap, next wave |
| tirth8205/code-review-graph | 33,333 | MIT | security | 86 | 27 | Local code-intelligence graph for MCP/CLI review — next batch |
| QwenAudio/CosyVoice | 25,078 | Apache-2.0 | media | 86 | 2 | Multilingual voice generation: inference/training/deployment — batch cap, next wave |
| hoppscotch/hoppscotch | 81,266 | MIT | devtools | 86 | 100 | Open-source API development ecosystem (Postman alternative) — 100MB monorepo, next batch |
| DLR-RM/stable-baselines3 | 14,175 | MIT | research | 85 | 5 | Reliable PyTorch RL algorithms (basename collision: registry skill 6816) — batch cap, next wave |
| microsoft/agent-lightning | 19,387 | MIT | research | 85 | 49 | Trainer to light up AI agents with RL, minimal code change — batch cap, next wave |
| bytecodealliance/wasmtime | 19,069 | Apache-2.0 | security | 85 | 176 | Fast secure WebAssembly runtime (sandbox substrate) — 176MB, next batch |
| ag2ai/faststream | 5,414 | Apache-2.0 | data-infra | 84 | 46 | Async Python event-driven services over Kafka/Rabbit/NATS/Redis — batch cap, next wave |
| smol-machines/smolvm | 7,527 | Apache-2.0 | security | 84 | 77 | Embeddable branchable VM to run agents safely locally — next batch (sandbox, pair with monty) |
| RLinf/RLinf | 5,888 | Apache-2.0 | robotics | 84 | 24 | RL infrastructure for embodied + agentic AI — batch cap, next wave |
| jrouwe/JoltPhysics | 13,930 | MIT | science | 84 | 34 | Multicore rigid-body physics/collision (C++) — batch cap, next wave |
| sxyazi/yazi | 44,394 | MIT | devtools | 84 | 10 | Blazing-fast Rust terminal file manager, async I/O — batch cap, next wave |
| CoplayDev/unity-mcp | 17,212 | MIT | mcp | 84 | 46 | Unity Editor bridge MCP for LLM game-dev tools — batch cap, next wave |
| pranshuparmar/witr | 23,776 | Apache-2.0 | devtools | 83 | 11 | Trace why a process/port/container/file is running — batch cap, next wave |
| gonum/gonum | 8,466 | BSD-3-Clause | science | 82 | 17 | Go numeric libraries: matrices, stats, optimization — batch cap, next wave |

## Deferred beyond top 50 (huge/GPU, sizes = GitHub repo-size read)

commaai/openpilot (66,961★, MIT, ~2.1GB, robotics OS), apache/superset
(76,156★, Apache-2.0, ~1.6GB BI), harry0703/MoneyPrinterTurbo (151,453★, MIT,
~534MB video-gen), Farama-Foundation/Gymnasium (~442MB), LibreChat-AI/LibreChat
(~402MB), openinterpreter/openinterpreter (~427MB), rerun-io/rerun (~310MB),
newton-physics/newton (~243MB GPU physics), plus multi-GB outliers skipped
outright (elastic/kibana ~19.6GB, stablyai/orca ~7.3GB). Remaining ~610 new
candidates stay in the scout pool (`ultra/new_horizons_wave3_scout.py`
regenerates; raw pool was /tmp, not persisted — rerun to refresh).

## Notes for parent registration

- Manifest: `ultra/new-horizons-wave3-manifest.json` — top50 entries with
  {name, repo_url, stars, license, category, score, downloaded_path, size_mb,
  size_bytes, study_only, head, vet, license_files}; deferred have
  downloaded_path=null, status=deferred.
- Basename collision: DLR-RM/stable-baselines3 vs registry skill idx 6816
  (name only, no URL) — repo itself is new; deferred anyway.
- Scripts: `ultra/new_horizons_wave3_scout.py`, `ultra/new_horizons_wave3_download.py`.
- Activation candidates (small/clean): rtk, ast-grep, TickWire, quant-trading-math,
  OpenRLHF, SkillSpector (vet Pocket skills with it), monty (sandbox substrate).

