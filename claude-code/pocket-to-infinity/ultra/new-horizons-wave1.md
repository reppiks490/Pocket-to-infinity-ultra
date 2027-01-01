# New Horizons Wave 1 — beyond the frontier (Pocket expansion)

Scouted 2026-12-29 CST at Dà's order: "substantially branching out into new
horizons new discoveries. It Must Be My POWER". Method: web search across
agents, quant/trading, data engineering, MCP servers, research/science, dev
infra, security (defensive only); ~210 named candidates checked, deduped vs
Pocket registry (9,376 records at scout time) by repo URL + full name +
basename, and excluded everything already in frontier top-50 / wave 2 /
wave 3 / the 51+ next queue (milvus, qdrant, kafka, flink, supabase etc.
stay in that queue, not relabelled as new). 62 of the first 191 candidates
were already in Pocket as catalog records (OpenHands, CrewAI, Letta, E2B,
Temporal, MCP reference servers, Playwright/Chrome DevTools MCP, FinRL,
gs-quant was NOT, promptfoo, langfuse, garak, PyRIT, semgrep, trivy,
QuestDB, ClickHouse, vLLM, llama.cpp, Ollama, OpenCode, AgentScope, Google
ADK, PyTorch, JAX...) — the list below is only what is genuinely NEW.

Scoring (100): benefit to Icarus/Pocket 40, uniqueness 20, stars/activity 20,
license openness 10, fit/effort 10. Stars are Dec-2026 web-search reads
(approximate, dated in sources; they move daily). License from search for
non-downloaded; downloaded batch license is from each repo's LICENSE file.
Copyleft / source-available = study-only, do not embed without license review.
Nothing downloaded was executed, installed, or imported. Shallow clones
(`--depth 1 --no-tags --single-branch`, LFS smudge skipped), quarantined at
`references/installed/frontier/<owner>-<repo>/`.

## Top 50 new horizons (all NEW vs Pocket 9,376)

| # | Repo | Stars | License | Category | Score | Why it matters |
|---|---|---|---|---|---|---|
| 1 | openclaw/openclaw | 397,001 | MIT | agent-harness | 97 | Largest horizon not in Pocket: personal multi-channel assistant, skills/cron/memory/canvas; harness+skills ecosystem. Vet text/hooks before any use |
| 2 | earendil-works/pi | 130,312 | MIT | agent-harness | 94 | Minimal extensible agent toolkit: unified LLM API, agent loop, TUI, coding CLI; forkable harness core |
| 3 | punkpeye/awesome-mcp-servers | 99,711 | MIT | mcp-index | 92 | Definitive MCP server directory; discovery map for next MCP waves |
| 4 | firecracker-microvm/firecracker | 38,433 | Apache-2.0 | security-sandbox | 91 | AWS microVM, ~125ms boot; strongest isolation for untrusted agent/strategy code (defensive) |
| 5 | agno-agi/agno | 43,611 | Apache-2.0 | agent-framework | 90 | Proactive agent platform/AgentOS, multimodal + memory; production agent patterns |
| 6 | a2aproject/A2A | 27,049 | Apache-2.0 | agent-protocol | 90 | Agent2Agent protocol (Linux Foundation): agent cards, task lifecycle; crew interoperability |
| 7 | ComposioHQ/composio | 31,721 | MIT | mcp-tools | 89 | Agent integration layer: 2,500+ toolkits, managed auth, tool search, sandboxed execution |
| 8 | goldmansachs/gs-quant | 15,350 | Apache-2.0 | quant | 89 | Goldman quant toolkit; offline timeseries risk/vol analytics without institutional credentials |
| 9 | CopilotKit/CopilotKit | 39,442 | MIT | agent-ui | 88 | Frontend stack for agents + generative UI; makers of AG-UI; human-in-the-loop surface |
| 10 | googleapis/mcp-toolbox | 17,375 | Apache-2.0 | mcp | 88 | Google MCP Toolbox for Databases; controlled agent SQL access |
| 11 | EleutherAI/lm-evaluation-harness | 14,780 | MIT | research-eval | 88 | Standard few-shot LLM benchmark harness, hundreds of tasks; eval discipline |
| 12 | browserbase/stagehand | 26,427 | MIT | browser-agent | 87 | AI browser SDK act/extract/observe; deterministic+AI hybrid web reach |
| 13 | feldera/feldera | 2,218 | MIT (enterprise-flag parts excluded) | data-incremental | 87 | Incremental computation (DBSP): SQL views maintained from deltas only; unique streaming/feature engine |
| 14 | pst-group/pysystemtrade | ~3,700 | GPL-3.0 study-only | quant-futures | 87 | Rob Carver systematic futures: vol targeting, diversification, rolls, IB production; closest CTA reference |
| 15 | sgl-project/sglang | 40,123 | Apache-2.0 | inference | 86 | High-performance LLM serving, prefix-heavy/agent workloads (GPU; deferred download) |
| 16 | apache/airflow | 48,063 | Apache-2.0 | data-orchestration | 86 | Workflow orchestration standard (huge; deferred) |
| 17 | ray-project/ray | 44,671 | Apache-2.0 | distributed | 86 | AI compute engine: distributed Python, training/serving/RL libraries |
| 18 | denoland/deno | 109,146 | MIT | dev-runtime | 85 | Secure JS/TS runtime, explicit permissions; sandboxed plugin/agent code |
| 19 | unslothai/unsloth | 85,423 | Apache-2.0 + AGPL parts study-only | training | 85 | Fast LoRA/QLoRA fine-tuning, local LLM training (GPU; license mix) |
| 20 | hiyouga/LlamaFactory | 76,739 | Apache-2.0 | training | 85 | Unified fine-tuning of 100+ LLMs/VLMs, config-driven |
| 21 | karpathy/nanoGPT | 66,005 | MIT | research-training | 84 | Simplest/fastest medium-GPT training reference |
| 22 | juanfont/headscale | ~47,500 | BSD-3-Clause | security-network | 84 | Self-hosted Tailscale control server; own the coordination plane (defensive) |
| 23 | tailscale/tailscale | 42,019 | BSD-3-Clause | security-network | 84 | WireGuard mesh VPN daemon/CLI (defensive; control server closed, see headscale) |
| 24 | facebookresearch/faiss | 41,964 | MIT | vector-index | 84 | Similarity-search index library under most vector DBs |
| 25 | mastra-ai/mastra | 30,413 | Apache-2.0 (ee/ excluded) | agent-framework | 83 | TypeScript agent framework: workflows, memory, evals, MCP client |
| 26 | chroma-core/chroma | 29,806 | Apache-2.0 | vector-db | 83 | Embedding/search store, embedded or server (cloud winding down; self-host) |
| 27 | Kilo-Org/kilocode | ~28,400 | MIT | coding-agent | 83 | Kilo Code: IDE/terminal coding agent (Cline/Roo lineage) |
| 28 | vercel/ai | ~28,600 | Apache-2.0 | agent-sdk | 83 | Vercel AI SDK: provider-unified LLM/agent UI streaming |
| 29 | huggingface/lerobot | ~28,400 | Apache-2.0 | robotics | 82 | "Transformers of embodied AI": robot datasets, policies, teleop/deployment |
| 30 | typesense/typesense | 27,191 | GPL-3.0 study-only | search | 82 | Typo-tolerant + vector/hybrid search engine |
| 31 | biomejs/biome | 26,600 | MIT/Apache-2.0 | dev-infra | 82 | Rust formatter/linter/toolchain for JS/TS |
| 32 | Skyvern-AI/skyvern | 23,768 | AGPL-3.0 study-only | browser-rpa | 82 | Vision+LLM browser workflow automation |
| 33 | pgvector/pgvector | 23,874 | PostgreSQL | vector-db | 82 | Vector search inside Postgres; often the correct answer |
| 34 | SWE-agent/SWE-agent | 21,000 | MIT | coding-agent | 81 | Research issue-fixing agent; agent-computer interface reference |
| 35 | camel-ai/camel | 18,156 | Apache-2.0 | multi-agent | 81 | First multi-agent framework; role-play/cooperation + OASIS social sim lineage |
| 36 | ag-ui-protocol/ag-ui | 16,291 | MIT | agent-protocol | 81 | Agent-user interaction event protocol (streaming, approvals, shared state) |
| 37 | weaviate/weaviate | 16,973 | BSD-3 + enterprise parts | vector-db | 80 | Hybrid-search vector DB with modules |
| 38 | debezium/debezium | 13,456 | Apache-2.0 | data-cdc | 80 | Low-latency change data capture for databases |
| 39 | dbt-labs/dbt-core | 12,962 | Apache-2.0 | data-transform | 80 | SQL transformation standard (Fusion engine is Elastic-licensed; core Apache) |
| 40 | tobymao/sqlglot | 9,911 | MIT | data-sql | 80 | SQL parser/transpiler/optimizer, 30+ dialects, no dependencies |
| 41 | sktime/sktime | 9,673 | BSD-3-Clause | quant-ts-ml | 79 | Unified time-series ML: forecasting/classification/regression, sklearn-compatible |
| 42 | falcosecurity/falco | 9,763 | Apache-2.0 | security-runtime | 79 | eBPF runtime security detection (defensive) |
| 43 | algorithmicsuperintelligence/openevolve | ~8,200 | Apache-2.0 | research-evolution | 79 | Open AlphaEvolve: evolutionary coding agent, MAP-Elites + cascade evaluation |
| 44 | NVIDIA-NeMo/Guardrails | ~7,900 | Apache-2.0 | security-llm | 78 | Programmable input/output/dialog rails for LLM agents (defensive) |
| 45 | guardrails-ai/guardrails | ~7,700 | Apache-2.0 | security-llm | 78 | Input/output guards, structured-output validation (defensive) |
| 46 | google-deepmind/open_spiel | 5,695 | Apache-2.0 | research-games | 78 | RL/search in games: imperfect-information, poker, social dilemmas; game-theory core |
| 47 | astroautomata/PySR | ~4,345 | Apache-2.0 | research-symbolic | 78 | Symbolic regression / equation discovery (moved from MilesCranmer/PySR) |
| 48 | man-group/ArcticDB | 3,104 | BSL-1.1 study-only | quant-tsdb | 77 | Serverless DataFrame database (Man Group); production use needs paid license |
| 49 | crystaldba/postgres-mcp | 3,529 | MIT | mcp | 77 | Postgres MCP: performance analysis, index tuning, health checks |
| 50 | google-deepmind/concordia | 2,034 | Apache-2.0 | research-simulation | 77 | Generative agent-based social/economic simulation with Game Master pattern |

Honorable mentions / next queue: trufflesecurity/trufflehog (~30,390, AGPL
study-only, secret scanning defensive), keycloak/keycloak (~38k Apache IAM),
envoyproxy/envoy (~29.5k Apache), apache/spark (44,870 Apache),
oven-sh/bun (97,646, custom license verify), SWE-agent/mini-swe-agent
(~10,900 MIT), blazickjp/arxiv-mcp-server (~3,400 Apache research MCP),
stefan-jansen/zipline-reloaded (~2,100 Apache), microsoft/EconML (causal,
stars unverified), laude-institute/terminal-bench, sierra-research/tau2-bench
(~2,400), openai/mle-bench (~1,776 MIT), Physical-Intelligence/openpi
(~14,400 VLA robotics), cilium/tetragon (~5,358 eBPF security observability),
getsops/sops + FiloSottile/age (secrets encryption), Infisical/infisical,
kuzudb/kuzu, FalkorDB/FalkorDB, ad-freiburg/qlever, unitycatalog/unitycatalog,
Eventual-Inc/Daft, ibis-project/ibis, malloydata/malloy, windmill-labs/windmill,
Z3Prover/z3, leanprover/lean4, pipecat-ai/pipecat, livekit/agents,
mediar-ai/screenpipe, microsoft/OmniParser, simular-ai/Agent-S (12,929 Apache),
awslabs/mcp (~9,377 Apache AWS MCP monorepo), docker/mcp-gateway,
stripe/agent-toolkit.

## Downloaded batch (quarantined)

15/15 downloaded, 0 failures, **3.24 GB** shallow actual (≤15 repos / ≤8GB
budget). Selection = top-14 by score + sqlglot (small, high fit); sglang /
airflow / ray / deno / unsloth deferred on size/GPU/license-mix. Frontier
wave 3 landed first (9,376 -> 9,406, idx 9377-9406); this batch registered
continuing after it: **Pocket 9,406 -> 9,421, idx 9407-9421** (records +
invoke_registry + ref_install, verified 15/15/15; `pocket.py invoke 9407`
and `search feldera` read back). DB backup:
`ultra/catalog-pre-new-horizons-wave1-backup.sqlite`. Manifest:
`ultra/new-horizons-wave1-manifest.json`; registry:
`ultra/new-horizons-registry.jsonl`; scripts `ultra/new_horizons_wave1.py`,
`ultra/new_horizons_register.py`; logs `ultra/new-horizons-wave1.log`,
`ultra/new-horizons-register.log`. Disk free after: 59G of 150G (wave 3 +
this wave + parallel work consumed the rest). Study-only: pysystemtrade
(GPL-3.0). Feldera LICENSE file reads MIT; enterprise-flag/documented
Enterprise-only parts remain excluded per its license text — verify per-file
before any reuse. OpenClaw/Pi/CopilotKit are agent harnesses with
skills/hooks — prompt-injection vet of text/hooks before any activation.
Nothing executed/installed/imported.

| idx | Repo | License (LICENSE file) | Size MB | Head | Vet shell/eval/net/cred |
|---|---|---|---|---|---|
| 9407 | openclaw/openclaw | MIT | 1029.3 | `b696f22a6e34` | 7803/8389/1276/19563 |
| 9408 | earendil-works/pi | MIT | 126.1 | `6549fef836a1` | 462/630/261/1844 |
| 9409 | punkpeye/awesome-mcp-servers | MIT | 3.6 | `98636ddf7060` | 0/0/0/0 |
| 9410 | firecracker-microvm/firecracker | Apache-2.0 | 50.4 | `4c4355622379` | 28/4/2/42 |
| 9411 | agno-agi/agno | Apache-2.0 | 101.9 | `37b2ca0532c8` | 119/69/204/2085 |
| 9412 | a2aproject/A2A | Apache-2.0 | 6.1 | `bdd9c9edfaeb` | 4/0/0/4 |
| 9413 | ComposioHQ/composio | MIT | 319.8 | `0eb52f8e725f` | 134/130/68/641 |
| 9414 | goldmansachs/gs-quant | Apache-2.0 | 47.8 | `5594e34ee35e` | 8/57/7/14 |
| 9415 | CopilotKit/CopilotKit | MIT | 244.1 | `b6c87101d988` | 343/380/327/3972 |
| 9416 | googleapis/mcp-toolbox | Apache-2.0 | 55.0 | `555207424325` | 27/0/9/145 |
| 9417 | EleutherAI/lm-evaluation-harness | MIT | 21.7 | `65a25f43a712` | 13/12/21/75 |
| 9418 | browserbase/stagehand | MIT | 104.1 | `5ef2e6f9e0c6` | 96/38/56/976 |
| 9419 | feldera/feldera | MIT (enterprise-flag excluded) | 188.9 | `69ec5829dcca` | 40/200/82/171 |
| 9420 | pst-group/pysystemtrade | GPL-3.0 study-only | 916.6 | `bbf5cf823e16` | 10/10/0/4 |
| 9421 | tobymao/sqlglot | MIT | 27.4 | `100ae206b616` | 6/8/0/13 |

Next new-horizons queue: top-50 ranks 15-50 not downloaded (sglang, airflow,
ray, deno, unsloth, LlamaFactory, nanoGPT, headscale, tailscale, faiss,
mastra, chroma, kilocode, vercel/ai, lerobot, typesense, biome, skyvern,
pgvector, SWE-agent, camel, ag-ui, weaviate, debezium, dbt-core, sktime,
falco, openevolve, NeMo Guardrails, guardrails-ai, open_spiel, PySR,
ArcticDB, postgres-mcp, concordia) + honorable mentions. Activation
candidates (small/clean vet): sqlglot, A2A, gs-quant offline timeseries,
mcp-toolbox, lm-evaluation-harness, awesome-mcp-servers (index parse).
Blockers: none for download/registration; activation needs per-item vet
(skills/hooks prompt-injection for harnesses), GPU decision for
sglang/unsloth/LlamaFactory, license review for copyleft/source-available.
