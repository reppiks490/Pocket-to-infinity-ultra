# ULTRA Phase 1 — ranking + Wave U1 activation (2026-12-29)

## Ranking
- Queue: `ultra/phase1-activation-queue.jsonl` — 255 unique artifacts ranked (3,225 registry records: 3,194 quarantined + 31 partial-weights; records duplicate shared clones, e.g. ECC 1,070 records = 1 artifact). Wave-1 five excluded (running elsewhere, now flipped `invocable_now_activated_venv` by that worker).
- Benefit 0-100 curated for ~180 known artifacts (trading/data/agents first), keyword fallback capped 82 for the rest; activation_ease scored separately (route, install hooks, clone size, license). Every row carries score_reasons, idxs, vet_flags.
- Routes: pip 95, service 33, data-only 20, repo-code 19, inspect 19, weights-blocked 15, pip? 13, binary 12, js 12, skills-text 11, java 3, other 3.

### Top 30
| rank | benefit | ease | route | artifact | U1 |
|---|---|---|---|---|---|
| 1 | 98 | 90 | pip | github.com/databento/databento-python | activated_pass |
| 2 | 96 | 90 | pip | github.com/nkaz001/hftbacktest | activated_pass |
| 3 | 95 | 90 | pip | github.com/pola-rs/polars | activated_pass |
| 4 | 95 | 90 | pip | pypi.org/project/polars | activated_pass |
| 5 | 94 | 90 | pip | github.com/duckdb/duckdb | activated_pass |
| 6 | 94 | 90 | pip | github.com/microsoft/qlib | activated_pass |
| 7 | 92 | 90 | pip | github.com/langchain-ai/langgraph | activated_pass |
| 8 | 92 | 90 | pip | github.com/mementum/backtrader | activated_pass |
| 9 | 92 | 90 | pip | github.com/optuna/optuna | activated_pass |
| 10 | 90 | 90 | pip | github.com/modelcontextprotocol/python-sdk | activated_pass |
| 11 | 90 | 90 | pip | github.com/nixtla/statsforecast | activated_pass |
| 12 | 90 | 90 | pip | github.com/openai/openai-agents-python | activated_pass |
| 13 | 90 | 90 | pip | github.com/scikit-learn/scikit-learn | activated_pass |
| 14 | 90 | 86 | pip | github.com/hudson-and-thames/mlfinlab | blocked_proprietary_license_not_activated |
| 15 | 90 | 80 | pip | github.com/pydantic/pydantic-ai | activated_pass |
| 16 | 90 | 35 | js-python | github.com/modelcontextprotocol/servers |  |
| 17 | 90 | 15 | dotnet-service | github.com/quantconnect/lean |  |
| 18 | 88 | 90 | pip | github.com/berriai/litellm | activated_pass |
| 19 | 88 | 90 | pip | github.com/cvxpy/cvxpy | activated_pass |
| 20 | 88 | 90 | pip | github.com/deepcharles/ruptures | activated_pass |
| 21 | 88 | 90 | pip | github.com/landtml/purgedcv | activated_pass |
| 22 | 88 | 90 | pip | github.com/microsoft/rd-agent |  |
| 23 | 88 | 47 | binary | github.com/astral-sh/uv |  |
| 24 | 88 | 40 | repo-code | github.com/jpmorganchase/abides-jpmc-public |  |
| 25 | 88 | 40 | repo-code | github.com/shine-5705/reconstructing-mbp-10-data-from-mbo-data |  |
| 26 | 88 | 30 | service | github.com/questdb/questdb |  |
| 27 | 87 | 90 | pip | github.com/online-ml/river | activated_pass |
| 28 | 86 | 90 | pip | github.com/dlt-hub/dlt | activated_pass |
| 29 | 86 | 90 | pip | github.com/nixtla/neuralforecast |  |
| 30 | 86 | 90 | pip | github.com/stanfordnlp/dspy |  |

## Wave U1 executed: 25/25 PASS, 26 artifacts / 103 records flipped invocable_now
Per item: static flagged-code inspection (`ultra/wave-u1-inspection.json`), isolated venv `activated/<name>/venv`, wheel-only pip install (`--only-binary=:all:`, no build hooks executed), `requirements.lock.txt` pinned freeze, synthetic smoke (`activated/<name>/smoke.py`) run in no-network sandbox. No keys, no orders, no live trading. Registry entrypoint points at venv python + smoke + lockfile.

| package (pinned) | venv MB | smoke evidence |
|---|---|---|
| alpaca-py==0.45.0 | 187.4 | PASS alpaca-py import, no client/key/order created |
| backtrader==1.9.78.123 | 18.1 | PASS backtrader 1.9.78.123 value 100000.0 |
| bytewax==0.21.1 | 45.3 | PASS bytewax dataflow constructed |
| cvxpy==1.10.0 | 513.6 | PASS cvxpy 1.10.0 [1.0, 0.0, 0.0] |
| databento==0.94.0, databento-dbn==0.79.0 | 417.3 | PASS databento 0.94.0 mbp-10 mbo |
| dlt==1.34.0 | 85.9 | PASS dlt 1.34.0 [{'sym': 'ES', 'px': 100.0}, {'sym': 'NQ', 'px': 200.0}] |
| duckdb==2.0.1 | 83.2 | PASS duckdb 2.0.1 (2.0, Decimal('6.0')) |
| financedatabase==2.5.2 | 606.5 | PASS financedatabase import offline |
| hftbacktest==2.4.4 | 841.2 | PASS hftbacktest 2.4.4 ['ADD_ORDER_EVENT', 'ALL_ASSETS', 'Any', 'BUY', 'BUY_EVENT', 'BacktestAsset', 'Backtest |
| langgraph==1.3.6, langgraph-checkpoint==4.4.2, langgraph-prebuilt==1.2.0, langgraph-sdk==0.4.17 | 92.0 | PASS langgraph {'x': 42} |
| litellm==1.116.0 | 419.8 | PASS litellm ? models priced: 7638 |
| mcp==2.4.1, mcp-types==2.4.1 | 58.9 | PASS mcp MCPServer tool registered |
| openai-agents==0.30.0 | 111.4 | PASS openai-agents Agent+tool constructed offline |
| optuna==5.1.0 | 126.6 | PASS optuna 5.1.0 0.0015 {'x': 1.961861079879768} |
| polars==2.2.0, polars-runtime-32==2.2.0 | 189.3 | PASS polars 2.2.0 [('ES', 101.0), ('NQ', 200.0)] |
| purgedcv==1.0.9 | 367.3 | PASS purgedcv splits [(78, 20), (77, 20), (77, 20), (77, 20), (79, 20)] |
| pydantic-ai==2.85.0, pydantic-ai-slim==2.85.0 | 290.1 | PASS pydantic-ai TestModel output 0 |
| pyqlib==0.9.7 | 1177.1 | PASS pyqlib 0.9.7 |
| river==0.27.0 | 239.0 | PASS river online MAE 1.922 |
| ruptures==1.1.10 | 229.5 | PASS ruptures v1.1.10 [50, 100] |
| scikit-learn==1.10.0 | 283.6 | PASS scikit-learn 1.10.0 0.995 |
| shap==0.54.1 | 372.2 | PASS shap 0.54.1 (5, 3) |
| statsforecast==2.1.1 | 578.3 | PASS statsforecast [[103.0, 100.0], [103.0, 101.0], [103.0, 102.0], [103.0, 103.0]] |
| tsfresh==0.22.0 | 649.6 | PASS tsfresh features (1, 10) |
| yfinance==1.9.0 | 238.8 | PASS yfinance 1.9.0 Ticker constructed, no fetch |

- Disk added by U1 venvs: **8.03 GB** (guardrail 20GB; disk 118G free after). Largest: pyqlib 1.18GB, hftbacktest 0.84GB, tsfresh 0.65GB, financedatabase 0.61GB.
- Note: /tmp is 512M tmpfs; parallel pip filled it once (statsforecast ENOSPC). TMPDIR now `ultra/tmp` in runner.

## Failures / quarantine reasons
- **mlfinlab (rank 14, benefit 90): NOT activated** — LICENSE.txt is a proprietary Hudson & Thames agreement, not OSS. Needs owner license acceptance. Swapped in yfinance.
- **pyqlib**: full dep resolution impossible wheel-only (`gym` has no py312 wheel). Activated core via `--no-deps` + manual wheel deps; gym/jupyter/nbconvert excluded, RL/jupyter features unavailable. Smoke = core import.
- Smoke/API fixes during wave (not package failures): duckdb 2.0 connect API, mcp 2.x MCPServer (FastMCP moved), purgedcv 1.0.9 requires prediction/evaluation times. All pass after fix.
- Deferred high-benefit (next waves): MCP servers (16, JS+Py), QuantConnect Lean (17, .NET service), RD-Agent (22, heavy), uv (23, binary), ABIDES + MBP-10 reconstruction (24-25, repo-code vet), QuestDB (26, service), neuralforecast/dspy (29-30, torch/heavy).
- evilginx2 ranked last (benefit 5, route blocked): phishing framework, do not activate.
- 15 partial-weights model artifacts ranked benefit<=45, route weights-blocked: need weight-download + runtime/GPU decision.

## Blockers / next
- pocket.py `invoke` still only prints registry record; it does not exec entrypoint even when invocable_now. Use entrypoint venv python directly until invoke wiring lands.
- Skills-text bundles (ECC 1,070 recs, ruflo 455, claude-plugins-official 80) need prompt-injection vetting of text/hooks before any use; not code activation.
- Service/binary/JS routes (QuestDB, ClickHouse, Grafana, uv, promptfoo, MCP servers) are next-wave candidates; each needs its own sandbox/service plan.
