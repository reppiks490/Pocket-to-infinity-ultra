# ULTRA Phase 3 — Frontier Wave 4 (25 deferred, download-only)

Downloaded 2026-12-30 CST (Dà approved all 07:50 CT). Queue = 25 deferred repos from `phase3-frontier-wave3.md`. Shallow clones (`--depth 1 --no-tags --single-branch`, LFS smudge skipped), quarantined at `references/installed/frontier/<owner>-<repo>/`. **Download only — registry DB NOT written** (parent single-writer registers idx 9422+; U3 lane concurrent). **Nothing executed, installed, or imported. No keys, no GitHub writes.** Benefit order, large monorepos (StockSharp/kafka/flink/milvus/redpanda/supabase) last; per-repo GitHub-API size pre-check where not rate-limited (403s after first calls — sequential clone + cumulative/disk checks still enforced). License from LICENSE file(s); tectonicdb/arroyo/redpanda hand-checked. Manifest sha256 = hash of sorted `relpath\0size\0file_sha256` lines (worktree, excl. .git). Vet = static occurrence counts only.

- Downloaded: **25/25, 0 skipped, 0 failed** (none already present in frontier — dedupe clean)
- Added: **4.63 GB** on disk (worktree+.git; wave cap ~10GB respected)
- Disk free: 62.8 GB at start -> 54.3 GB at report (45G stop / 40G review not approached; parallel U3/other work also consuming)
- Blocked/never untouched: mlfinlab, evilginx2 (not in queue).
- Basename collisions for parent registration: supabase/supabase vs Pocket 7239/8900, daytonaio/daytona vs 5381 (plugin/skill records, not the repos).
- **daytonaio/daytona is a gutted repo**: README says core moved to a private codebase June 2026, unmaintained; tree is README+assets only (3 files, 0.3 MB), LICENSE only at old v0.190.0 tag. Parent may choose not to register / register as study-only stub.

## Study-only (copyleft / BSL / custom / no-license — do not embed without license review)

- 0b01/tectonicdb — GPL-3.0-or-later (from LICENSE file; hand-verified GPLv3 header text) [copyleft]
- surrealdb/surrealdb — BSL-1.1 (from LICENSE file) [source-available/unclassified]
- timescale/timescaledb — Timescale-TSL + Apache-2.0 (from LICENSE file) [source-available/unclassified]
- daytonaio/daytona — NO LICENSE FILE FOUND — all rights reserved by default; study-only [no-license]
- open-webui/open-webui — present_unclassified: Open WebUI License (from LICENSE file) [source-available/unclassified]
- StockSharp/StockSharp — present_unclassified: StockSharp Custom License Notice (from LICENSE file) [source-available/unclassified]
- redpanda-data/redpanda — BSL-1.1 + RCL (no root LICENSE; licenses/bsl.md + licenses/rcl.md in tree) [source-available/unclassified]

Notes: surrealdb BSL-1.1; timescaledb TSL (community Apache-2.0 parts + TSL enterprise); open-webui custom Open WebUI License (post-2025 contributions; older MIT/BSD-3 per LICENSE_NOTICE); StockSharp proprietary custom EULA, not open source; redpanda no root LICENSE, BSL+RCL under licenses/. Agent-ish repos (gstack, MetaGPT, Memori, aideml, opik, open-webui, daytona) carry skills/hooks/prompts — prompt-injection vet of text/hooks before any use.

| Repo | Category | License | Study-only | Size MB | Head | Vet shell/eval/net/cred | Status |
|---|---|---|---|---|---|---|---|
| 0b01/tectonicdb | tick-database | GPL-3.0-or-later (from LICENSE file; hand-verified GPLv3 header text) | YES | 126.8 | `c0c6819c1eae` | 0/0/0/0 | downloaded |
| fasiondog/hikyuu | quant-framework | Apache-2.0 (from LICENSE file) | no | 116.8 | `8b0c045fa1b5` | 38/115/35/37 | downloaded |
| ArroyoSystems/arroyo | stream-processing | Apache-2.0 + MIT (from LICENSE-APACHE/LICENSE-MIT; hand-verified MIT permission text) | no | 26.5 | `fbf15e9d698b` | 0/2/1/1 | downloaded |
| qdrant/qdrant | vector-database | Apache-2.0 (from LICENSE file) | no | 53.5 | `59dc45d1027f` | 23/4/432/15 | downloaded |
| lancedb/lancedb | vector-database | Apache-2.0 (from LICENSE file) | no | 95.1 | `84dc38de480d` | 115/168/62/265 | downloaded |
| pocketbase/pocketbase | backend | MIT (from LICENSE file) | no | 20.1 | `7f2773ec234b` | 0/68/12/3 | downloaded |
| surrealdb/surrealdb | database | BSL-1.1 (from LICENSE file) | YES | 117.4 | `1b73f91bc12f` | 12/114/33/41 | downloaded |
| timescale/timescaledb | timeseries-database | Timescale-TSL + Apache-2.0 (from LICENSE file) | YES | 60.7 | `dc8715d7935b` | 4/0/6/39 | downloaded |
| apache/iceberg | table-format | Apache-2.0 (from LICENSE file) | no | 80.6 | `f7ea01160a74` | 0/676/1/31 | downloaded |
| delta-io/delta | table-format | Apache-2.0 (from LICENSE file) | no | 75.6 | `1280a7b077a2` | 31/157/0/83 | downloaded |
| dolthub/dolt | versioned-database | Apache-2.0 (from LICENSE file) | no | 66.3 | `091a6ecaf3b5` | 3/117/3/46 | downloaded |
| fivetran/great_expectations | data-quality | Apache-2.0 (from LICENSE file) | no | 365.1 | `8af0e83b93a5` | 73/124/12/212 | downloaded |
| daytonaio/daytona | agent-sandbox | NO LICENSE FILE FOUND — all rights reserved by default; study-only | YES | 0.3 | `ec4c21b2d597` | 0/0/0/0 | downloaded |
| garrytan/gstack | agent-harness | MIT (from LICENSE file) | no | 119.1 | `ba4d4468a997` | 6806/1391/128/5812 | downloaded |
| FoundationAgents/MetaGPT | multi-agent | MIT (from LICENSE file) | no | 60.0 | `11cdf466d042` | 38/37/14/43 | downloaded |
| MemoriLabs/Memori | agent-memory | Apache-2.0 (from LICENSE file) | no | 8.0 | `574b1ea3e876` | 19/0/15/372 | downloaded |
| WecoAI/aideml | ml-agent | MIT (from LICENSE file) | no | 1.8 | `b39bb0e145e7` | 0/4/0/22 | downloaded |
| comet-ml/opik | llm-eval | Apache-2.0 (from LICENSE file) | no | 738.1 | `a222f66b4fbb` | 100/44/109/691 | downloaded |
| open-webui/open-webui | llm-ui | present_unclassified: Open WebUI License (from LICENSE file) | YES | 91.0 | `8f8ff29b4c6e` | 8/46/97/1142 | downloaded |
| StockSharp/StockSharp | trading-platform | present_unclassified: StockSharp Custom License Notice (from LICENSE file) | YES | 186.4 | `83035fbecd7b` | 4/0/0/2 | downloaded |
| apache/kafka | streaming | Apache-2.0 (from LICENSE file) | no | 112.9 | `9cfe7bcc5ca6` | 25/7/891/30 | downloaded |
| apache/flink | stream-processing | Apache-2.0 (from LICENSE file) | no | 275.5 | `0f55b3e30e93` | 2/1166/50/170 | downloaded |
| milvus-io/milvus | vector-database | Apache-2.0 (from LICENSE file) | no | 230.4 | `8ba0b9187c5a` | 88/126/100/272 | downloaded |
| redpanda-data/redpanda | streaming | BSL-1.1 + RCL (no root LICENSE; licenses/bsl.md + licenses/rcl.md in tree) | YES | 70.4 | `d99448713fc7` | 41/13/129/63 | downloaded |
| supabase/supabase | backend-platform | Apache-2.0 (from LICENSE file) | no | 1531.6 | `b44f82403f37` | 35/59/111/1090 | downloaded |

Manifest: `ultra/phase3-frontier-wave4-manifest.json`, log `ultra/phase3-frontier-wave4.log`, script `ultra/frontier_wave4.py`. Parent to register idx 9422+ from manifest (repo, url, category, license, study_only, size_mb/bytes, head, vet, manifest_sha256, path).
