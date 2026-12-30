# ULTRA Phase 3 — Frontier Wave 2 (top-50 remainder)

Downloaded 2026-12-29 CST. All 30 remaining queued repos from `phase3-frontier-top50.md`
(ranks 7, 10-12, 18, 20, 23, 25-27, 29-39, 41, 43-50 — wave 1 had taken 20 of the top 50,
skipping these). Shallow clones (`--depth 1 --no-tags --single-branch`, LFS smudge skipped),
quarantined at `references/installed/frontier/<owner>-<repo>/`. **Nothing executed, installed,
or imported.** No GitHub writes. Dedupe vs Pocket 9,346 by repo URL + name: 0 duplicates.
Stars are the 2026-12-29 wave-1 read. License from each repo's LICENSE file (3 hand-verified:
Riskfolio-Lib BSD-3, QuantLib BSD-3, pathway **BSL-1.1 source-available** — classifier initially
matched embedded Apache text; corrected). Manifest sha256 = hash of sorted
`relpath\0size\0file_sha256` lines (worktree, excl. .git). Vet = static occurrence counts.

- Downloaded: **30/30, 0 failures**
- Added: **7.59 GB** on disk (worktree+.git)
- Pocket: **9,346 -> 9,376 records**, idx 9347-9376
  (records + invoke_registry + ref_install rows; searchable via pocket.py, verified)
- Disk free after: 95.4 GB (118G at wave start; parallel U2 work also consumed disk)
- Copyleft study-only: firecrawl, FinceptTerminal, backtesting.py, cryptofeed (all AGPL-3.0).
  Source-available study-only: pathway (BSL-1.1). No license file: awesome-quant (study-only).
- Biggest: codebase-memory-mcp 1.86GB, cryptofeed 1.57GB (262 files — large data blobs),
  llama_index 0.87GB, hermes-agent 0.49GB. Note for activation vet: hermes/deepseek-harness
  are agent harnesses with skills/hooks — prompt-injection vet of text/hooks before any use.

| idx | Rank | Repo | Stars | License | Size MB | Head | Vet shell/eval/net/cred |
|---|---|---|---|---|---|---|---|
| 9347 | 7 | hummingbot/hummingbot | 21,928 | Apache-2.0 | 21.7 | `3351adad0a09` | 4/3/5/81 |
| 9348 | 10 | NousResearch/hermes-agent | 277,537 | MIT | 492.3 | `80f282029efe` | 5674/1074/1459/9092 |
| 9349 | 11 | deepseek-ai/deepseek-harness | 302,393 | MIT | 275.4 | `c66d0951286d` | 1107/991/433/1964 |
| 9350 | 12 | firecrawl/firecrawl | 225,537 | AGPL-3.0 | 37.6 | `7badcba56cce` | 2/34/123/493 |
| 9351 | 18 | DeusData/codebase-memory-mcp | 50,476 | MIT | 1857.9 | `59ae66b1d01d` | 263/99/678/668 |
| 9352 | 20 | thedotmack/claude-mem | 124,564 | Apache-2.0 | 157.5 | `0a3fc0fcff45` | 1232/638/735/5970 |
| 9353 | 23 | microsoft/graphrag | 37,574 | MIT | 29.9 | `9f837908c0ca` | 3/2/0/18 |
| 9354 | 25 | infiniflow/ragflow | 96,695 | Apache-2.0 | 111.2 | `a14bbb40cd8f` | 9/58/81/181 |
| 9355 | 26 | langchain-ai/langchain | 151,334 | MIT | 64.0 | `637122efe78a` | 36/5/23/176 |
| 9356 | 27 | run-llama/llama_index | 53,417 | MIT | 867.4 | `84453fa82764` | 36/26/245/918 |
| 9357 | 29 | amazon-science/chronos-forecasting | 6,649 | Apache-2.0 | 3.8 | `4d9f563ed543` | 0/14/1/3 |
| 9358 | 30 | stefan-jansen/machine-learning-for-trading | 22,814 | MIT | 298.3 | `a6b773efc8fd` | 116/122/42/378 |
| 9359 | 31 | wilsonfreitas/awesome-quant | 31,927 | NO LICENSE FILE FOUND — all rights reserved by default; study-only | 1.0 | `c285428fce3d` | 13/2/6/24 |
| 9360 | 32 | ZhuLinsen/daily_stock_analysis | 78,954 | MIT | 70.7 | `f697714e94d5` | 114/64/485/1798 |
| 9361 | 33 | Fincept-Corporation/FinceptTerminal | 35,216 | AGPL-3.0 | 225.4 | `cb5f4c75d4a1` | 35/716/182/330 |
| 9362 | 34 | jesse-ai/jesse | 8,966 | MIT | 132.2 | `f7c5c46a97de` | 30/36/198/84 |
| 9363 | 35 | kernc/backtesting.py | 9,571 | AGPL-3.0 | 6.4 | `ca2e2611621e` | 0/0/0/2 |
| 9364 | 36 | ranaroussi/quantstats | 8,174 | Apache-2.0 | 4.0 | `d1a214fb906e` | 0/0/0/0 |
| 9365 | 37 | skfolio/skfolio | 2,843 | BSD-3-Clause | 15.0 | `ff52189cc3ae` | 1/25/2/3 |
| 9366 | 38 | dcajasn/Riskfolio-Lib | 4,731 | BSD-3-Clause | 156.9 | `539e65f7f91d` | 0/479/0/9 |
| 9367 | 39 | lballabio/QuantLib | 7,988 | BSD-3-Clause | 49.1 | `0f65db6d3e41` | 1/6/4/2 |
| 9368 | 41 | bmoscon/cryptofeed | 3,129 | AGPL-3.0 | 1566.2 | `0eb40d634325` | 0/0/0/11 |
| 9369 | 43 | simonlin1212/global-stock-data | 2,137 | Apache-2.0 | 1.0 | `e4f8fbca4e18` | 0/1/0/2 |
| 9370 | 44 | pathwaycom/pathway | 61,808 | BSL-1.1 — source-available, limited use; study-only pending license review | 420.8 | `7a9aa0ec6dc3` | 60/62/103/269 |
| 9371 | 45 | cocoindex-io/cocoindex | 12,084 | Apache-2.0 | 67.4 | `845d72493dcc` | 24/22/26/268 |
| 9372 | 46 | risingwavelabs/risingwave | 9,484 | Apache-2.0 | 118.9 | `81299456436e` | 69/389/36/104 |
| 9373 | 47 | docling-project/docling | 72,579 | MIT | 372.1 | `9ebc351f19ea` | 44/19/41/109 |
| 9374 | 48 | stanford-oval/storm | 32,106 | MIT | 12.0 | `fb951af7744d` | 0/1/8/133 |
| 9375 | 49 | Future-House/paper-qa | 9,849 | Apache-2.0 | 63.3 | `c692d0dfeac4` | 0/4/2/37 |
| 9376 | 50 | UKGovernmentBEIS/inspect_ai | 3,712 | MIT | 94.6 | `9fb4c9e259c7` | 231/2298/67/535 |

Manifests: `ultra/phase3-frontier-wave2-manifest.json`, log `ultra/phase3-frontier-wave2.log`,
script `ultra/frontier_wave2.py`, registry `ultra/phase3-frontier-registry.jsonl` (all 50 now
downloaded_quarantined), DB backup `ultra/catalog-pre-frontier-wave2-backup.sqlite`.

## Next frontier queue (wave 3, from top-50 report 51+)
Trading: paperswithbacktest/awesome-systematic-trading, TA-Lib/ta-lib-python,
PyPortfolio/PyPortfolioOpt, goldspanlabs/optopsy, rgaveiga/optionlab,
jasonstrimpel/volatility-trading, visualHFT/VisualHFT, joaquinbejar/OrderBook-rs,
0b01/tectonicdb, Lumiwealth/lumibot, pmxt-dev/pmxt, AI4Finance-Foundation/FinRobot,
StockSharp/StockSharp, fasiondog/hikyuu, edtechre/pybroker.
Agents/MCP: 666ghj/MiroFish, sansan0/TrendRadar, HKUDS/nanobot, headroomlabs-ai/headroom,
garrytan/gstack, google-gemini/gemini-cli, openai/codex, anthropics/claude-code, cline/cline,
aaif-goose/goose, FoundationAgents/MetaGPT, langgenius/dify, open-webui/open-webui.
Memory/knowledge: supermemoryai/supermemory, MemoriLabs/Memori, plastic-labs/honcho,
datalab-to/marker, SakanaAI/AI-Scientist-v2, WecoAI/aideml, meilisearch/meilisearch.
Data/infra: ArroyoSystems/arroyo, redpanda-data/redpanda, timescale/timescaledb,
milvus-io/milvus, qdrant/qdrant, lancedb/lancedb, surrealdb/surrealdb, supabase/supabase,
pocketbase/pocketbase, apache/kafka, apache/flink, apache/iceberg, delta-io/delta,
dolthub/dolt, fivetran/great_expectations, daytonaio/daytona.
Eval: confident-ai/deepeval, comet-ml/opik, gepa-ai/gepa, SWE-bench/SWE-bench.
Dedupe each vs Pocket 9,376 before cloning; expect several already present via catalog routes.
