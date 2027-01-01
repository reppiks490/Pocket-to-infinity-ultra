# ULTRA Program — Pocket to Infinity expansion

Started 2026-12-29 19:37 CT at Dà's order: finish everything we have, then go
substantially farther across GitHub's biggest/most advanced/most unique/most
beneficial projects, tools, servers, systems. More power, knowledge,
capability, reach.

## State after Wave U1 (2026-12-29 evening, verified)

- Pocket total: **9,346 records** (9,326 catalog + 20 frontier registered).
- Invocable: 1,000 bound routes + 594 references + Sugra 149 (parallel wiring)
  + 13 keyless gateway tools (Phase 2) + 103 records / 26 artifacts Wave U1.
- Disk: 118G free of 150G. Wave U1 venvs +8.03GB; frontier downloads +1.09GB.
- `pocket.py invoke` prints registry record; entrypoint exec wiring still owed.

## Phases

### Phase 1 — finish what we have (quarantined activation)
255 unique artifacts ranked (covering 3,225 records) in
`ultra/phase1-activation-queue.jsonl`. Wave U1: **25/25 activated PASS**
(databento, hftbacktest, polars, duckdb, pyqlib-core, langgraph, backtrader,
optuna, mcp sdk, statsforecast, openai-agents, scikit-learn, pydantic-ai,
litellm, cvxpy, ruptures, purgedcv, river, dlt, bytewax, alpaca-py, tsfresh,
shap, financedatabase, yfinance) — wheel-only installs, isolated venvs,
no-network synthetic smokes, registry flipped.
Blocked: mlfinlab (proprietary license, owner decision), evilginx2 (phishing,
never), 15 partial-weights models (runtime/GPU decision).
Next queue: MCP servers, RD-Agent, ABIDES, MBP-10-reconstruct, neuralforecast,
dspy, Lean (.NET), services (QuestDB/ClickHouse/Grafana), skills bundles
(ECC/ruflo — prompt-injection vet of text/hooks first).

### Phase 2 — gateway unlocks
13 tools wired keyless and verified (Firecrawl 3, CoinGecko 9, Scite 1).
Tavily keyless 429'd on shared IP — free key fixes.
Free-key queue for Dà (87 tools, $0): FMP 28, FactorWeave 14, Massive 4,
Firecrawl key 41. Then TinyFish, Tavily, Exa, TickerLayer, Nimble, Consensus.
Paid option with Icarus case: Unusual Whales Basic $150/mo ($125 annual) —
only behind an options-flow hypothesis. ~2,400 media/dev/productivity tools
skipped on purpose. Detail: `ultra/phase2-gateway-unlocks.md`.

### Phase 3 — GitHub frontier beyond catalog
431 unique repos found, 385 new vs Pocket; top-50 scored in
`ultra/phase3-frontier-top50.md`. Top: TradingAgents 127,863★, Vibe-Trading,
freqtrade, vnpy, QuantDinger, ai-hedge-fund, worldmonitor, deer-flow,
Scrapling, crawl4ai, context7. **20 downloaded quarantined (1.09GB)**,
registered idx 9327–9346, searchable. Copyleft (freqtrade GPL, worldmonitor/
OpenViking/firecrawl AGPL) = study/reference unless license-reviewed.
Next frontier queue in phase3 report (MiroFish, TrendRadar, dify, memory
systems, streaming DBs, eval tools, TA-Lib, options tools...).
Next activation candidates (small, clean vet): tradingmcp, TradingAgents,
ai-hedge-fund, timesfm, barter-rs.

### Phase 4 — knowledge/reach
Everything indexed in Pocket registry; `pocket.py search/invoke` covers
frontier. Owed: entrypoint exec in pocket.py invoke; custom skill refresh
each wave; frontier activation waves join Phase 1 queue.

## Pace / disk / allowance math

- Activation wave = 25 artifacts ≈ +8GB venvs, ~1-2h agent time. Remaining
  ranked queue 230 artifacts, but benefit drops steeply after top ~75;
  realistic program: 3 more waves (75 artifacts, ~+20GB) captures most value,
  then benefit-gated singles. Disk guardrail: report before +50GB cumulative;
  hard stop review at 40G free.
- Frontier wave = 20 repos ≈ +1.1GB shallow. Top-50 remainder + next queue
  ≈ 2-3 more waves, ~+5GB. Cheap; discovery is the cost, not disk.
- Gateway: free keys = 87 tools for 4 signups by Dà; paid only on hypothesis.
- Allowance: waves run as parallel subagents; throttle to 3 concurrent
  workers; quality gate = smoke pass + license check, never count-chasing.
  Stop/throttle rules: 429 = hard stop that provider; license-blocked =
  owner decision; copyleft = study-only; phishing/hostile = never;
  weights >10GB = explicit decision; any system execution-risk check
  demanding fresh approval = stop batch, relay exact question.

## Next waves (in order)
1. U2 activation: frontier clean five (tradingmcp, TradingAgents,
   ai-hedge-fund, timesfm, barter-rs) + next Phase-1 pip-route items.
2. Dà free keys: FMP, FactorWeave, Massive, Firecrawl (+87 tools).
3. pocket.py invoke entrypoint exec wiring.
4. Frontier wave 2 downloads from top-50 remainder + next queue.
5. Skills-bundle prompt-injection vet (ECC 1,070 records / 1 artifact).

## Wave U2 + frontier wave 2 (2026-12-29 evening)
- U2 activation: STOPPED by system execution-risk check, fresh explicit approval required (question in REPORT-ACTIVATION-WAVE-U2.md). Batch of 20 ready: frontier five + rdagent, neuralforecast, dspy, autogen-agentchat, datafusion, scipy, darts, mem0ai, aider-chat, pyarrow, ruff, browser-use, graphiti-core, smolagents, dagster. 0 flipped.
- Invoke exec wired: pocket.py invoke --run works for wave1+U1 shapes, scrubbed env, timeout/exit codes, refusals with exact blocker. All 30 venvs/110 records verified PASS. Report ultra/REPORT-INVOKE-EXEC.md.
- ECC skills vet: 1,070 records, 0 malicious-pattern, 534 clean / 532 suspicious / 4 metadata-only, flipped to vetted_data_only_*; hooks/MCP surfaces are code, not approved. Paperclip bundle has 2 malicious-pattern records (do not load). Report ultra/skills-bundle-vet.md.
- Frontier wave 2: 30/30 downloaded quarantined, Pocket 9,346 -> 9,376 (idx 9347-9376), +7.59GB, disk 95.4G free. Top-50 exhausted. Report ultra/phase3-frontier-wave2.md.
- Invocable total ~1,866 unchanged (U2 pending approval). U3 queue: U2 batch on approval, frontier wave 3 (51+ list in wave2 report), sampled-bundle registry flips + ~482 skill records vet, Dà free keys (+87 tools).

## Wave U2 activation EXECUTED (2026-12-29 evening, Dà approved 20:50 CT)
- 17/20 PASS, 107 records flipped invocable_now (104 -> 211). Frontier: tradingmcp, TradingAgents (TS build), ai-hedge-fund (local aihf) PASS.
- FAIL rdagent (pandarallel no wheel). STOPPED timesfm (3.0 weights non-commercial license, owner decision). Study-only barter-rs (crates, no binary).
- mem0ai qualification: import+config PASS only, Memory() unproven offline. neuralforecast CPU torch.
- pocket.py invoke --run verified exit 0 on 8 newly activated incl. frontier three; refusals exit 3 timesfm/barter-rs.
- Disk 87G free of 150G (was 89G). Detail REPORT-ACTIVATION-WAVE-U2.md (EXECUTED section).
- Invocable components: 1,000 bound routes + registry invocable_now 211 + activated_venv 7 + muse_native/connected 676 + public_api_no_key 60 = 1,954.
- U3 queue: frontier wave 3 downloads, next Phase-1 pip items after rank 59, sampled-bundle flips + ~482 skill vet, Dà free keys, timesfm weights decision, rdagent sdist-exception decision.

## Wave U3 prep (2026-12-29, static only, pending Dà approval)
- Batch of 20 Phase-1 pip items ranks 60-104 ready in REPORT-ACTIVATION-WAVE-U3-PREP.md: e2b, google-adk, jax, agent-framework, prefect, dowhy, econml, mlflow, akshare, gpt-researcher, feast, pymc, gluonts, evidently, pyrit, faster-whisper, dvc, zizmor, jupyterlab, agentscope. PyPI-verified licenses (all MIT/Apache/BSD) + cp312 wheels; 130 records, 79 clean quarantined flips (51 vetted skill-text records not to overwrite).
- Swaps vs strict rank: letta OUT (PyPI identity drift to Letta Code CLI), garak OUT (torch>=2.13/transformers tree); jupyterlab IN (BSD-3 verified, 45 quarantined), agentscope IN.
- Blockers confirmed: phoenix Elastic-2.0 owner decision; semgrep LGPL / serena-agent GPL-3 / tigramite GPL-3 study-only; crewai license blank on PyPI; mlfinlab/timesfm-weights/rdagent-sdist decisions unchanged. Disk 72G free at prep; est. U3 venvs 6-12GB.
- Execution-risk check will fire: exact approval question in the U3 prep report. 0 installed/flipped in prep.
- U4 queue after U3: agentdojo/ortools/sec-edgar-downloader/mcp-use/pymoo + crewai LICENSE verify, binary-route wave, frontier wave 3, Dà free keys.

## Frontier wave 3 (2026-12-29 evening)
- 30/30 downloaded quarantined (shallow full-tree, LFS skipped), 0 failures, +2.93GB.
  Pocket 9,376 -> **9,406** (idx 9377-9406; frontier kind 118 -> 148). Nothing
  executed/installed; DB backup `ultra/catalog-pre-frontier-wave3-backup.sqlite`.
- Selection: 30 highest-benefit of 55-repo 51+ list (trading first: TA-Lib,
  PyPortfolioOpt, optopsy, optionlab, lumibot, pmxt, FinRobot, pybroker...; agents:
  MiroFish, nanobot, gemini-cli, codex, claude-code, cline, goose, dify; memory/eval:
  supermemory, honcho, marker, meilisearch, deepeval, gepa, SWE-bench). Dedupe vs
  9,376 by URL+name+basename: 0 dup. Resumed an interrupted pass (25/30 cloned).
- Study-only 11: awesome-systematic-trading (no license), optopsy/MiroFish/honcho
  (AGPL), optionlab/volatility-trading/lumibot/TrendRadar (GPL), claude-code
  (proprietary), AI-Scientist-v2 (custom), meilisearch (MIT core + BSL-1.1 EE).
  marker weights = modified OpenRAIL-M (code Apache) — weights decision pre-activation.
  gepa hand-verified MIT. Agent harnesses need prompt-injection vet before any use.
- Disk 62.7G free at wave end (~59G minutes later, parallel snapshot/U-work; 87G at
  brief). Guardrails intact: wave ≤10GB, 40G review line not approached.
  Detail `ultra/phase3-frontier-wave3.md`.
- Wave 4 queue: deferred 25 (23 new + supabase/daytona basename collisions) —
  infra monorepos (kafka/flink/milvus/redpanda/timescaledb/qdrant/lancedb/iceberg/
  delta/dolt/StockSharp/hikyuu/tectonicdb...) + gstack/MetaGPT/open-webui/Memori/
  aideml/opik. Size-check per repo, keep wave ≤~10GB.

## New horizons wave 1 (2026-12-29 evening, Dà: "substantially branching out")
- Scouted beyond frontier top-50/wave2/wave3/51+ queue across agents, quant,
  data eng, MCP, research/science, dev infra, security (defensive only).
  ~210 candidates checked; 62/191 first pass already in Pocket catalog
  (OpenHands, CrewAI, Letta, E2B, Temporal, MCP servers, FinRL, promptfoo,
  langfuse, garak, semgrep, trivy, QuestDB, ClickHouse, vLLM, Ollama,
  OpenCode...). Top-50 NEW scored in `ultra/new-horizons-wave1.md`.
  Top: openclaw/openclaw 397,001★ MIT, earendil-works/pi 130,312★ MIT,
  punkpeye/awesome-mcp-servers 99,711★, firecracker 38,433★ Apache,
  agno 43,611★, A2A 27,049★, Composio 31,721★, gs-quant 15,350★,
  CopilotKit 39,442★, mcp-toolbox 17,375★, lm-evaluation-harness 14,780★,
  stagehand, feldera (incremental SQL/DBSP), pysystemtrade (GPL study-only).
- Downloaded top batch: **15/15 quarantined shallow, 3.24GB**, 0 failures,
  nothing executed/installed. Registered after frontier wave 3 landed:
  Pocket 9,406 -> **9,421** (idx 9407-9421). DB backup
  `ultra/catalog-pre-new-horizons-wave1-backup.sqlite`; manifest/registry in
  `ultra/new-horizons-wave1-manifest.json`, `ultra/new-horizons-registry.jsonl`.
- Study-only: pysystemtrade GPL-3.0. Feldera MIT with enterprise-flag parts
  excluded. Harnesses (openclaw/pi/CopilotKit) need skills/hooks
  prompt-injection vet before activation. Disk 59G free of 150G after.
- Next: new-horizons ranks 15-50 (sglang, airflow, ray, deno, unsloth,
  LlamaFactory, nanoGPT, headscale/tailscale, faiss, mastra, chroma,
  pgvector, SWE-agent, camel, ag-ui, debezium, dbt-core, sktime, falco,
  openevolve, guardrails, open_spiel, PySR, ArcticDB BSL, postgres-mcp,
  concordia) + activation candidates sqlglot/A2A/gs-quant/mcp-toolbox/
  lm-eval. GPU + license decisions gate sglang/unsloth/copyleft items.

## Wave U3 activation EXECUTED (2026-12-30, Dà approved 07:50 CT "I approve it all")
- 17/20 PASS, 3 FAIL wheel-only gate (dvc→antlr4-python3-runtime no wheel,
  gpt-researcher→docopt no wheel, pyrit→ecoji no wheel; no sdist taken).
- 75 records flipped invocable_now (211→286); 51 vetted skill-text records
  protected from overwrite (prefect 4, mlflow 9, feast 9, jupyterlab 29).
- Invocable total 1,954 → 2,029. Pocket 9,421 records. Disk 53G free.
- Qualifications: e2b/akshare/faster-whisper import-only, gluonts
  dataset-layer, google-adk/agent-framework/agentscope offline
  construction/dummy-model, jupyterlab version/extension-list no server.
- Detail REPORT-ACTIVATION-WAVE-U3.md; lanes ultra/wave-u3-lane{A,B,C,D}.json.
- Next: U4 pip (agentdojo/ortools/sec-edgar-downloader/mcp-use/pymoo +
  crewai LICENSE), binary-route wave, frontier wave 4, new-horizons
  15-50, sampled-bundle flips, free keys. Sdist-exception decisions
  (rdagent/dvc/gpt-researcher/pyrit) + timesfm/mlfinlab/phoenix = Dà's.

## Expansion 2026-12-30 (Dà approved all 07:50 CT) — frontier wave4 + new-horizons wave2 + sampled flips
- Frontier wave 4: **25/25 downloaded quarantined, 4.63GB**, idx 9422-9446.
  tectonicdb(GPL study), hikyuu, arroyo, qdrant, lancedb, pocketbase,
  surrealdb(BSL study), timescaledb(TSL study), iceberg, delta, dolt,
  great_expectations, daytona(no-license study; gutted stub, core private),
  gstack, MetaGPT, Memori, aideml, opik, open-webui(custom study),
  StockSharp(proprietary study), kafka, flink, milvus, redpanda(BSL study),
  supabase. Detail ultra/phase3-frontier-wave4.md + manifest.
- New-horizons wave 2: **18/18 downloaded quarantined, 2.21GB**, idx 9447-9464
  (nanoGPT, headscale, faiss, mastra, vercel/ai, pgvector, SWE-agent, camel,
  ag-ui, dbt-core, sktime, openevolve, NeMo Guardrails, guardrails-ai, PySR,
  ArcticDB BSL study-only, postgres-mcp, concordia). Deferred 17: sglang,
  airflow, ray, deno, unsloth, LlamaFactory, lerobot (huge/GPU), tailscale,
  chroma, kilocode, typesense(GPL), biome, skyvern(AGPL), weaviate, debezium,
  falco, open_spiel. Detail ultra/new-horizons-wave2.md + manifest.
- Pocket **9,421 -> 9,464 records** (frontier 206), invocable unchanged by
  expansion (quarantined); with U3, invocable total 2,029. Disk 51G free.
  Registry single-writer: ultra/register_expansion_20261230.py, backup
  ultra/catalog-pre-expansion-20261230-backup.sqlite. Nothing executed.
- Sampled-bundle flips DONE: **771 flipped** (143 vetted_data_only_clean,
  563 vetted_data_only_suspicious, 65 vetted_metadata_only, 0 malicious;
  mem0 56 invocable_now + paperclip 2 injection-flagged skipped untouched).
  Invocable in flipped set = 0. Script ultra/flip_registry_skills_vet_sampled.py,
  backup ultra/catalog-pre-skills-vet-sampled-backup.sqlite.
- Next queue: U4 activation, new-horizons deferred 17 + honorable mentions,
  frontier activation candidates (sqlglot/A2A/gs-quant/mcp-toolbox/lm-eval),
  free keys (+87), T-001 Releases move before 2027-01-01 link expiry.
  Decisions: sdist exceptions, timesfm/mlfinlab/phoenix, GPU items.

## Connector-unlock flip EXECUTED (2026-12-30, Dà approved full queue 07:50 CT)
- Audit: ~/workspace/proactivity/2026-12-30-connector-unlock-audit/AUDIT.md
  (live tool lists, exact name match; no flip by service name).
- **245 records flipped** invocable_after_connect /
  matches_muse_connector_after_connect -> invocable_now_muse_native_or_connected:
  Vercel 170, Runway 27, Figma 29, Descript 15, plugin leads FLUX/Krea/
  Lovable/Replit 4. Entrypoints set per connector CLI; cautions kept in
  blocker (Runway per-call approval; Lovable/Replit read-only first
  connection, writes need upgrade; FLUX/Krea credits not verified free).
- 231 non-exposed Vercel/Runway/Figma/Descript records NOT flipped, stay
  blocked (reviewed connector subsets).
- Backup ultra/catalog-pre-connector-unlock-20261230-backup.sqlite;
  single-writer transaction, assert 245.
- Invocable total **2,029 -> 2,274** (1,000 bound + muse_native/connected
  921 + invocable_now 286 + public_api 60 + activated_venv 7).
  Pocket 9,464 records. Verified pocket.py invoke exit 0 on samples per
  service (4030/3511/1672/1448/8827/9309/8782/8706) + search routing.

## Discovery expansion 2026-12-30 (Dà order, Pepe partition issue #40)
- Pepe: no claim in repo (TASKS/ROSTER/issues/commits checked); Muse claimed T-016, reserved T-017 for Pepe, partition proposed in issue #40, awaiting his reply.
- Composio: public catalog 2,627 toolkits (2,408 deduplicated public per llms-full); 183 already in Pocket; 2,444 new registered as tool records idx 9465-11908, invocable_after_connect, blocker COMPOSIO_API_KEY (keyless API verified 401) + provider auth. 0 invocable until key. Manifest ultra/composio-toolkits-manifest.json.
- New-horizons wave3: 660 new candidates scouted, top50 scored, 28 downloaded quarantined 1.20GB idx 11909-11936 (ponytail 222k, rtk, CowAgent, anything-llm, PageIndex, SkillSpector, TickWire, tf-quant-finance...; mcp-for-blender GPL study-only). ~610 candidates remain in pool.
- Pocket total 11,936 records, invocable 2,274 unchanged. Disk 69G free.

## Deferred downloads T-014 (2026-12-30, Dà approve-all)
- **51/52 downloaded quarantined, 9.21GB scanned**: deferred 17/17
  (sglang, airflow, ray, deno, unsloth, LlamaFactory, lerobot, tailscale,
  chroma, kilocode, typesense GPL study, biome, skyvern AGPL study,
  weaviate, debezium, falco, open_spiel) + honorable 34/35 (mini-swe-agent
  through spark/envoy/bun/lean4/keycloak; tau2-bench 1,099MB largest).
  Only Infisical deferred (clone index-pack >15min shared CPU, partial
  ~595MB removed, exact size unmeasured; API sizing rate-limited 403).
- Study-only 11: skyvern/typesense/unsloth/trufflehog/FalkorDB/windmill
  copyleft, weaviate EE, sops MPL, OmniParser CC-BY, screenpipe commercial,
  bun per-file verify. Nothing executed/installed/imported.
- Registry single-writer (backup catalog-pre-deferred-downloads, BEGIN
  IMMEDIATE, max re-checked in txn): parallel lanes had moved records
  9,464 -> 11,936, wave registered idx 11937-11987, records -> 11,987;
  existing rows/flips untouched. Disk 50.6GiB free at start, ~68.6GiB at
  report (external cleanup; 40G guardrail never approached).
- Detail ultra/deferred-downloads-wave.md + manifest. Next: Infisical solo
  retry; small/clean activation candidates; GPU + skills/hooks vet gates.

## Discovery broadening 2026-12-30 (Dà: don't limit yourself)
- HF/papers: 933 new scouted, 250 curated registered, 53 downloaded code/config-only 0.614GB (no weights).
- Packages PyPI/npm/crates: 3,290 new, 905 registered, 116 downloaded quarantined 0.480GB.
- MCP registries/awesome: 108,823 new catalog entries harvested (official registry 112,022 exhaustive); registered downloaded+corroborated>=3 slice = 1,504; 29 downloaded 0.292GB. Remaining ~107k in manifest, spam-filter before bulk registration. Smithery/Glama full lists key-blocked.
- Kaggle/data APIs/VSCode/Chrome: 538 registered, 71 repos downloaded 0.854GB.
- Pocket total 15,183 records, invocable 2,274 unchanged (new = catalog/quarantined/blocked honestly). Disk 68G free.

## Wave U4 activation EXECUTED (2026-12-30 daily lane, Dà approve-all)
- 20/20 PASS isolated venvs wheel-only sandboxed offline smokes, 5.50GB venvs,
  disk 66G free. 36 records flipped invocable_now (286->322), 3 vetted crewai
  protected. Invocable total 2,274 -> 2,310. Pocket 15,183 records.
- Items: agentdojo, ortools, sec-edgar-downloader (ticker fetch mocked),
  mcp-use, pymoo, crewai, checkov, snyk-agent-scan, perspective-python,
  10xgraph, arviz, diffusers (+torch 2.9.1+cpu, scheduler only, no weights),
  locust, CausalPy, sympy, meltano (CLI verified outside sandbox), dash,
  geopandas, mujoco, astropy. Detail REPORT-ACTIVATION-WAVE-U4.md.
- Next: frontier activation candidates sqlglot/A2A/gs-quant/mcp-toolbox/lm-eval,
  Phase-1 next ranks, free keys, T-001 Releases before 2027-01-01.

## Wave U5 activation EXECUTED (2026-12-30, Dà explicit authorization 15:16 CT)
- First attempt stopped on execution-risk fresh-approval demand; Dà authorized
  explicitly ("I authorize u5 work substantially"). **18/20 PASS, 1 FAIL,
  1 study-only**, isolated venvs wheel-only/digest-verified prebuilt/npm
  integrity, sandboxed offline smokes, 3.89GB venvs, disk 55G free at report
  (parallel lanes consuming; 63G at start).
- 23 records flipped invocable_now (322->345); invocable total 2,310 -> **2,333**.
  Pocket 16,400 records (registry 15,400 re-checked in BEGIN IMMEDIATE txn;
  Infisical lane had not registered at flip). Backup catalog-pre-u5-flip.
- PASS: sqlglot, a2a-sdk (spec record), gs-quant (inspect), toolbox-server
  binary wheel, mini-swe-agent, arxiv-mcp-server, zipline-reloaded, ibis,
  open_spiel, ast-grep-cli binary wheel, skillspector, pydantic-monty
  (feed_run eval), qiskit, biopython, rdkit, age prebuilt roundtrip,
  rtk-oss prebuilt, tickwire npm. FAIL lm-eval (sqlitedict no wheel, sdist
  decision). Study-only falco (release assets debug symbols only, kernel
  driver). Verified invoke --run exit 0 x5, refusals exit 3 lm-eval/falco.
  Detail REPORT-ACTIVATION-WAVE-U5.md; lanes ultra/wave-u5-lane{A,B,C,D}.json.
- Next: sdist exceptions, falco route, free keys, T-001 Releases pre-2027-01-01.

## MCP enrichment wave 3 (2026-12-30, Dà standing approve-all)
- Enriched 2,829 repos via GitHub API metadata only (38 connector search
  calls, star-banded mcp-server >=100 complete + 14 category queries >=30;
  38 direct unauthenticated /repos for bulk-only pool, 2x404, no 429).
  1,086 intersected held manifest; direct bulk sample mostly 0-star
  (24/38), confirming wave-2 spam verdict.
- Registered quality slice **611** (stars>=50, pushed>=2025-12-30, known
  SPDX, no farm/x402/dup; 8 star-velocity anomalies held): Pocket
  **16,401 -> 17,012** (idx 16402-17012; 578 mcp / 33 frontier), invocable
  **2,333 unchanged** (28 downloaded_quarantined, 583 catalog-only, 64
  copyleft study-only). Downloaded top batch 28/30 quarantined, 1.651GB
  (2 clone timeouts catalog-only). Disk 64G free. Backup
  catalog-pre-mcp-enrichment-wave3, BEGIN IMMEDIATE, 0 dup in txn.
  Detail ultra/mcp-enrichment-wave3.md + manifest + enriched cache.
- Next: stars 30-99 enrichment band, download next batch from 583
  catalog-only passers, activation vet downloaded MCPs, anomaly/LICENSE
  manual vet. ~106,185 manifest entries still held, mostly 0-star
  single-source; do not bulk-register unenriched.

## MCP wave 4 (2026-12-30, Dà standing approve-all)
- Lane A stars 30-99 enrichment: 612 candidates (313 band 30-49, 299
  50-99); downloaded next 30 wave3 catalog-only quarantined 0.634GB
  (553 remain, 22 large solo). Lane B manual vet: anomalies 7 register/
  1 hold, no-license 50 register/2 hold/15 reject. Lane C activation vet
  static only, PASS 0 — smokes stopped on execution-risk fresh-approval
  demand, question in ultra/mcp-wave4-laneC.json (smoke order mcpo ->
  dembrandt -> ghidramcp -> mobile-mcp).
- Registered single-writer **669** (idx 17013-17681, 64 study-only):
  Pocket **17,012 -> 17,681**, invocable **2,333 unchanged**. Disk ~63G
  free. Detail ultra/mcp-wave4.md + laneA/B/C JSON.
- Next: lane-C smoke approval, download batches (wave4 669 + wave3 553),
  stars 15-29 enrichment, Composio/free keys, T-001 Releases pre-2027-01-01.

## MCP wave 5 (2026-12-30, Dà standing approve-all)
- Stars 15-29 enrichment: 542 candidates (26 study-only); downloads
  42 quarantined 1.856GB; activation vet static PASS 0 (smokes stopped
  on execution-risk fresh-approval demand).
- Registered single-writer **542** (idx 17682-18223): Pocket
  **17,681 -> 18,223**, invocable **2,333 unchanged**. Disk ~62G free.
  Detail ultra/mcp-wave5.md. Commits 9e914caf..261635d2.

## MCP wave 6 (2026-12-30, Dà standing approve-all)
- Lane A downloads 43 quarantined 1.211GB (45 attempts, solomd timeout
  later landed solo, zeus-options-terminal timeout catalog-only);
  remaining pool 1,679. Lane B stars 10-14: 406 candidates
  (18 study-only). Lane C solo-large: 19 downloaded 6.368GB,
  19 deferred (ripwire oversize + 18 batch-cap).
- Registered single-writer **406** (idx 18224-18629, 0 dup), flipped
  **62 unique downloads** (7.579GB, 9 study-only) to
  downloaded_quarantined with paths/flags: Pocket
  **18,223 -> 18,629**, invocable **2,333 unchanged (honest)** —
  MCP smokes NOT run, await Dà approval. Disk ~56GiB free.
  Backup catalog-pre-mcp-wave6-backup.sqlite. Detail ultra/mcp-wave6.md.
- Next: smoke approval, download pool 1,679+406 stars order,
  solo deferred 18, stars 5-9 enrichment, Composio/free keys,
  T-001 Releases pre-2027-01-01/02 expiry.

## MCP wave 7 (2026-12-31, Dà standing approve-all)
- Lane A downloads 44 quarantined 2.127GB (45 attempts, zeus retry
  landed study-only, biomcp actual-oversize removed); queue 2,066
  (1,679-19 solo+406). Lane B stars 5-9: 500 candidates
  (19 study-only, 47 paced calls, no 429, search-cap truncation
  noted). Lane C solo-large: 24 downloaded 5.302GB incl. ripwire
  529MB resolved, 2 clone-timeout deferred (Aria-Icons, msp-skills).
- Registered single-writer **500** (idx 18630-19129, 0 dup), flipped
  **68 unique downloads** (7.428GB, 13 study-only) to
  downloaded_quarantined with paths/flags: Pocket
  **18,629 -> 19,129**, invocable **2,345** (+12 smoke-lane parallel
  flips preserved; wave7 flipped none). Disk ~52G free.
  Backup catalog-pre-mcp-wave7-backup.sqlite. Detail ultra/mcp-wave7.md.
- Next: download queue 1,998+500 stars order, solo retry
  Aria/msp/biomcp, stars 1-4 enrichment, Composio/free keys,
  T-001 Releases pre-2027-01-01/02 expiry.

## MCP wave 8 (2026-12-31, Da approved 04:01 CT explicitly)
- Staged enrichment pushed b2231cb4. Lane A downloads **45/48,
  0.781GB new** (9 study-only, 3 timeouts removed); solo trio:
  msp-skills 1.177GB + biomcp 0.376GB downloaded_quarantined,
  Aria-Icons deferred oversize (extracted 3.85GB > 2.5GB cap, removed).
- Sandboxed offline smokes on wave7 46 queue: **PASS 13 / FAIL 33**,
  flipped PASS-only, invocable **2,345 -> 2,358**; pocket invoke
  samples verified. FAIL reasons honest in ultra/mcp-smoke-wave8.md
  (key-required, build/alias, trading static, oversize monorepos,
  disk-quota Errno 122 on parallel installs).
- Registered single-writer **1,046** stars1-4 candidates
  (idx 19130-20175, 0 dup, 44 study-only) + **47 download flips**:
  Pocket **19,129 -> 20,175**, invocable **2,358**. Disk ~49GiB free.
  Detail ultra/mcp-wave8.md.
- Next: download pool ~2,453, Aria oversize decision, smoke FAIL
  retries, stars1-4 remainder/wave9, Composio/free keys, T-001
  Releases pre-2027-01-01/02 expiry.
