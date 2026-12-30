# New Horizons Wave 2 — top batch download (quarantined only)

Downloaded 2026-12-30 CST at Dà's approval ("approve all", 07:50 CT).
Queue = ranks 15–50 in `ultra/new-horizons-wave1.md` top-50 table
(sqlglot rank 40 already downloaded in wave 1, idx 9421).
Selection = 18 highest benefit/size ratio; huge/GPU-heavy deferred
(see below). Shallow clones (`--depth 1 --no-tags --single-branch`,
LFS smudge skipped) to `references/installed/frontier/<owner>-<repo>/`,
disk checked before each clone (floor 45G free, wave cap ~8GB — neither
hit). License from each repo's LICENSE file; copyleft/source-available
= study-only. Static vet counts shell/eval/net/cred (regex hits, not
findings). **Nothing executed/installed/imported. Registry DB NOT
written** — parent single-writer registers after frontier wave 4
(U3 activation lane also writing). Manifest:
`ultra/new-horizons-wave2-manifest.json`; script
`ultra/new_horizons_wave2.py`; log `ultra/new-horizons-wave2.log`.

## Downloaded batch (quarantined)

18/18 downloaded, 0 failures, 0 already-present, **2.21 GB** shallow
actual (cap ~8GB). Disk free 62.8GB → 56.8GB during this wave
(53G per `df -h` after, parallel frontier wave 4 / U3 also consuming;
review threshold 40G not approached). Study-only: **ArcticDB**
(BSL-1.1 — production use needs paid license). Mastra is Apache-2.0
outside `ee/` directories (separate `ee/LICENSE`, excluded — verify
per-file before reuse).

| Rank | Repo | Score | Category | License (LICENSE file) | Size MB | Head | Vet shell/eval/net/cred |
|---|---|---|---|---|---|---|---|
| 21 | karpathy/nanoGPT | 84 | research-training | MIT | 1.0 | `3adf61e154c3` | 0/10/2/4 |
| 22 | juanfont/headscale | 84 | security-network | BSD-3-Clause | 475.1 | `fe073de1c621` | 0/12/20/13 |
| 24 | facebookresearch/faiss | 84 | vector-index | MIT | 18.8 | `5cd85277c07f` | 27/8/5/39 |
| 25 | mastra-ai/mastra | 83 | agent-framework | Apache-2.0 (ee/ excluded) | 434.2 | `ebceff110cbe` | 679/921/624/6247 |
| 28 | vercel/ai | 83 | agent-sdk | Apache-2.0 | 151.4 | `f86e2d714fbe` | 81/73/117/554 |
| 33 | pgvector/pgvector | 82 | vector-db | PostgreSQL | 1.1 | `e0ad4e01eb01` | 0/0/0/0 |
| 34 | SWE-agent/SWE-agent | 81 | coding-agent | MIT | 67.2 | `3ea751c087f3` | 13/2/17/42 |
| 35 | camel-ai/camel | 81 | multi-agent | Apache-2.0 | 233.1 | `e1414804a2c7` | 62/26/218/653 |
| 36 | ag-ui-protocol/ag-ui | 81 | agent-protocol | MIT | 105.2 | `d86577218659` | 133/38/69/603 |
| 39 | dbt-labs/dbt-core | 80 | data-transform | Apache-2.0 | 191.1 | `b0c589603a98` | 10/148/28/49 |
| 41 | sktime/sktime | 79 | quant-ts-ml | BSD-3-Clause | 75.6 | `eeb1f3207a6c` | 24/118/9/12 |
| 43 | algorithmicsuperintelligence/openevolve | 79 | research-evolution | Apache-2.0 | 13.5 | `b9cf0b54eaec` | 105/33/10/163 |
| 44 | NVIDIA-NeMo/Guardrails | 78 | security-llm | Apache-2.0 | 36.7 | `2d427deaf1c4` | 95/19/40/637 |
| 45 | guardrails-ai/guardrails | 78 | security-llm | Apache-2.0 | 23.7 | `06d0ff2c5f9b` | 13/0/8/67 |
| 47 | astroautomata/PySR | 78 | research-symbolic | Apache-2.0 | 6.7 | `a306393b1888` | 13/13/3/54 |
| 48 | man-group/ArcticDB | 77 | quant-tsdb | BSL-1.1 **study-only** | 96.5 | `aa4a1426f708` | 39/25/30/190 |
| 49 | crystaldba/postgres-mcp | 77 | mcp | MIT | 1.8 | `d5cce9ac5a61` | 3/0/0/12 |
| 50 | google-deepmind/concordia | 77 | research-simulation | Apache-2.0 | 275.5 | `4e1d1429e39f` | 15/8/69/45 |

## Deferred queue remaining (17 of ranks 15–50)

Huge/GPU-heavy per task: sglang (15), airflow (16), ray (17),
deno (18), unsloth (19, +AGPL parts), LlamaFactory (20),
lerobot (29). Large monorepos / study-only engines for a later wave:
tailscale (23, headscale taken instead), chroma (26),
Kilo-Org/kilocode (27), typesense (30, GPL-3.0 study-only),
biome (31), Skyvern-AI/skyvern (32, AGPL-3.0 study-only),
weaviate (37, +enterprise parts), debezium (38), falco (42),
open_spiel (46). Plus wave-1 honorable mentions.

Next step: parent registers these 18 (idx after 9421 / frontier
wave 4) as quarantined; activation needs per-item vet (mastra/camel/
ag-ui are agent frameworks — skills/hooks prompt-injection vet;
headscale is network control plane, defensive use only).
