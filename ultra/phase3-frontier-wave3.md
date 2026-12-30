# ULTRA Phase 3 — Frontier Wave 3 (51+ queue, benefit-selected 30)

Downloaded 2026-12-29 CST (resumed after an interrupted first pass that had
cloned 25/30 unregistered; remaining 5 cloned on resume, all 30 then scanned +
registered in one pass). Selection: 30 highest-benefit of the 55-repo 51+ list in
`phase3-frontier-wave2.md` — Icarus trading first, then agent harness/memory/eval.
Huge infra monorepos deferred to wave 4 (disk/benefit). Shallow clones
(`--depth 1 --no-tags --single-branch`, LFS smudge skipped), full tree, quarantined
at `references/installed/frontier/<owner>-<repo>/`. **Nothing executed, installed,
or imported. No keys, no GitHub writes.** Dedupe vs Pocket 9,376 by repo URL +
name + basename: 0 duplicates among the 30. License from each repo's LICENSE
file(s); mixed/custom hand-checked (meilisearch, marker, dify, AI-Scientist-v2,
claude-code). Manifest sha256 = hash of sorted `relpath\0size\0file_sha256`
lines (worktree, excl. .git). Vet = static occurrence counts only.

- Downloaded: **30/30, 0 failures**
- Added: **2.93 GB** on disk (worktree+.git; wave cap ~10GB respected)
- Pocket: **9,376 -> 9,406 records**, idx 9377-9406
  (records + invoke_registry + ref_install rows; searchable via pocket.py, verified)
- Disk free after: 62.7 GB at wave end, ~59G minutes later (87G at task brief; parallel snapshot/U-work also consumed disk; 40G review line not approached)
- Guardrails: stop/report before +50GB cumulative, review at 40G free — neither triggered.
- Blocked/never untouched: mlfinlab (proprietary), evilginx2 (phishing, never).

## Study-only (copyleft / BSL / custom / no-license — do not embed without license review)

- paperswithbacktest/awesome-systematic-trading — NO LICENSE FILE FOUND — all rights reserved by default; study-only [no-license]
- goldspanlabs/optopsy — AGPL-3.0 (from LICENSE file) [copyleft]
- rgaveiga/optionlab — GPL-3.0 (from LICENSE file) [copyleft]
- jasonstrimpel/volatility-trading — GPL-3.0 (from LICENSE file) [copyleft]
- Lumiwealth/lumibot — GPL-3.0 (from LICENSE file) [copyleft]
- 666ghj/MiroFish — AGPL-3.0 (from LICENSE file) [copyleft]
- sansan0/TrendRadar — GPL-3.0 (from LICENSE file) [copyleft]
- anthropics/claude-code — present_unclassified: © Anthropic PBC. All rights reserved. Use is subject to Anthropic's [Commercial  (from LICENSE file) [source-available/unclassified]
- plastic-labs/honcho — AGPL-3.0 (from LICENSE file) [copyleft]
- SakanaAI/AI-Scientist-v2 — present_unclassified: The AI Scientist Source Code License (from LICENSE file) [source-available/unclassified]
- meilisearch/meilisearch — BSL-1.1 + MIT + present_unclassified: The OpenLDAP Public License (from LICENSE file) [source-available/unclassified]

Notes: meilisearch core is MIT (LICENSE-MIT) but enterprise_editions are BSL-1.1
(LICENSE-EE, non-production only) — flagged study-only conservatively.
datalab-to/marker code is Apache-2.0, but its model weights are under a modified
AI Pubs OpenRAIL-M MODEL_LICENSE — weights decision before any activation download.
langgenius/dify LICENSE in-tree is plain Apache-2.0 (no extra appendix terms found).
anthropics/claude-code is proprietary (© Anthropic, commercial terms) — study-only.
gepa-ai/gepa initially classified unclassified (MIT text without 'MIT License'
header); hand-verified standard MIT permission text, registry corrected, not study-only.
Agent harnesses (nanobot, gemini-cli, codex, claude-code, cline, goose, dify,
MiroFish, TrendRadar, FinRobot, AI-Scientist-v2) carry skills/hooks/prompts —
prompt-injection vet of text/hooks before any use, per ECC precedent.

| idx | Repo | Category | License | Size MB | Head | Vet shell/eval/net/cred |
|---|---|---|---|---|---|---|
| 9377 | paperswithbacktest/awesome-systematic-trading | quant-index | NO LICENSE FILE FOUND — all rights reserved by default; study-only | 1.3 | `0b9d2416a113` | 0/0/11/1 |
| 9378 | TA-Lib/ta-lib-python | trading-indicators | BSD-2-Clause | 29.5 | `02ba0aae0b5d` | 3/2/3/15 |
| 9379 | PyPortfolio/PyPortfolioOpt | portfolio-risk | MIT | 20.9 | `a6638d2e06da` | 2/1/0/0 |
| 9380 | goldspanlabs/optopsy | options-backtest | AGPL-3.0 | 6.1 | `252335573f8d` | 0/5/1/49 |
| 9381 | rgaveiga/optionlab | options-backtest | GPL-3.0 | 4.8 | `ea2fa69f7541` | 0/0/0/0 |
| 9382 | jasonstrimpel/volatility-trading | options-volatility | GPL-3.0 | 0.8 | `031860892846` | 0/0/0/0 |
| 9383 | visualHFT/VisualHFT | hft-orderbook | Apache-2.0 | 36.7 | `1e0561a1d70a` | 0/0/0/0 |
| 9384 | joaquinbejar/OrderBook-rs | hft-orderbook | MIT | 7.3 | `2b7f05215604` | 0/0/0/0 |
| 9385 | Lumiwealth/lumibot | trading-engine | GPL-3.0 | 724.4 | `25420b4b5fdb` | 121/65/279/1475 |
| 9386 | pmxt-dev/pmxt | prediction-markets | MIT | 12.4 | `4a367d812541` | 33/16/65/343 |
| 9387 | AI4Finance-Foundation/FinRobot | trading-agents | Apache-2.0 | 68.4 | `6b1a4f7588b9` | 12/7/118/65 |
| 9388 | edtechre/pybroker | backtesting | Apache-2.0 | 8.8 | `6402780da88d` | 2/4/63/6 |
| 9389 | 666ghj/MiroFish | agent-simulation | AGPL-3.0 | 16.1 | `7657031ac011` | 7/0/6/55 |
| 9390 | sansan0/TrendRadar | macro-intel | GPL-3.0 | 34.4 | `a0bf3b4e759b` | 4/0/32/64 |
| 9391 | HKUDS/nanobot | agent-harness | MIT | 48.7 | `548a1524f401` | 328/149/107/399 |
| 9392 | headroomlabs-ai/headroom | agent-context | Apache-2.0 | 122.1 | `0497539f95e9` | 413/45/277/1467 |
| 9393 | google-gemini/gemini-cli | coding-agent | Apache-2.0 | 136.8 | `d27a9316881a` | 759/32/49/1429 |
| 9394 | openai/codex | coding-agent | Apache-2.0 | 159.7 | `cfbdbdcc4a63` | 271/53/96/381 |
| 9395 | anthropics/claude-code | coding-agent | present_unclassified: © Anthropic PBC. All rights reserved. Use is subject to Anthropic's [Commercial  | 30.2 | `0ae17467611f` | 2/22/2/26 |
| 9396 | cline/cline | coding-agent | Apache-2.0 | 121.1 | `9989d14323e8` | 242/197/100/2062 |
| 9397 | aaif-goose/goose | coding-agent | Apache-2.0 | 680.2 | `250d77def390` | 39/95/32/121 |
| 9398 | langgenius/dify | agent-platform | Apache-2.0 | 230.0 | `964d806d36ab` | 282/190/201/811 |
| 9399 | supermemoryai/supermemory | agent-memory | MIT | 137.9 | `56fcad606a7b` | 2/2/25/194 |
| 9400 | plastic-labs/honcho | agent-memory | AGPL-3.0 | 44.5 | `425aa399b008` | 59/1/65/340 |
| 9401 | datalab-to/marker | document-ai | Apache-2.0 | 20.8 | `7695e4c5827a` | 3/0/9/34 |
| 9402 | SakanaAI/AI-Scientist-v2 | research-agent | present_unclassified: The AI Scientist Source Code License | 10.4 | `e248f3b4cc49` | 9/4/7/21 |
| 9403 | meilisearch/meilisearch | search | BSL-1.1 + MIT + present_unclassified: The OpenLDAP Public License | 54.0 | `e324d79e7941` | 0/7/0/1 |
| 9404 | confident-ai/deepeval | eval | Apache-2.0 | 82.7 | `faddf9fdd909` | 22/47/29/539 |
| 9405 | gepa-ai/gepa | eval-optimization | MIT (from LICENSE file; hand-verified MIT permission text) | 76.6 | `787d151907ea` | 31/15/31/50 |
| 9406 | SWE-bench/SWE-bench | eval | MIT | 6.1 | `02e7a74ffd0b` | 37/10/5/15 |

Manifest: `ultra/phase3-frontier-wave3-manifest.json`, log
`ultra/phase3-frontier-wave3.log`, script `ultra/frontier_wave3.py`, registry
`ultra/phase3-frontier-registry.jsonl` (80 rows: 50 top-50 + 30 wave 3), DB backup
`ultra/catalog-pre-frontier-wave3-backup.sqlite` (taken before registration).

## Next frontier queue (wave 4, deferred 25 from 51+ list)
Dedupe re-checked vs Pocket 9,376: 23 new, 2 basename-only collisions
(supabase/supabase vs records 7239/8900, daytonaio/daytona vs 5381 — plugin/skill
records, not the repos; decide register-as-repo vs skip).
Trading/infra-heavy: 0b01/tectonicdb, StockSharp/StockSharp, fasiondog/hikyuu,
ArroyoSystems/arroyo, redpanda-data/redpanda, timescale/timescaledb,
milvus-io/milvus, qdrant/qdrant, lancedb/lancedb, surrealdb/surrealdb,
pocketbase/pocketbase, apache/kafka, apache/flink, apache/iceberg, delta-io/delta,
dolthub/dolt, fivetran/great_expectations, supabase/supabase, daytonaio/daytona.
Agents/memory/eval: garrytan/gstack, FoundationAgents/MetaGPT, open-webui/open-webui,
MemoriLabs/Memori, WecoAI/aideml, comet-ml/opik.
Wave 4 sizing warning: kafka/flink/milvus/redpanda/supabase/StockSharp are large
monorepos — clone in benefit order with per-repo size check, keep wave ≤~10GB.
