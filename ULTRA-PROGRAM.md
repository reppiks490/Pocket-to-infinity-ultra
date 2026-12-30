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
