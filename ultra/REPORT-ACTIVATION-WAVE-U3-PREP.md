# Pocket Wave U3 activation — PREPARATION ONLY, pending fresh explicit approval (2026-12-29)

## Status
Static review only. NO code was installed, built, imported, or executed for
this prep. No registry flips, no repo push, no TASKS/ACCESS/snapshot changes.
Sources: `ULTRA-PROGRAM.md`, `REPORT-ACTIVATION-WAVE-U2.md` (executed
2026-12-29 evening, Dà approved 20:50 CT, 17/20 PASS, 107 records flipped),
`ultra/REPORT-PHASE1-U1.md`, and `ultra/phase1-activation-queue.jsonl`
(255 ranked artifacts). Host: Python 3.12.3, x86_64, disk 87G free of 150G.

## Selection rule
Strict rank order from rank 60 (U2 ended at rank 59 dagster), pip route
only, skipping: already-activated duplicates (67 yfinance, 77
financedatabase — both U1 PASS), GPU/weights/runtime items (80 vllm),
license-unclassified (81 serena-agent NOASSERTION), and non-pip routes
(binary 69–70/82–85/89, repo-code 71–72/88/90–91, js 73/87/92,
skills-text 86, service 93–94). Result: 20 artifacts, ranks 60–101,
59 registry records if all pass. All licenses MIT or Apache-2.0 per queue;
no proprietary/copyleft item in batch.

Wheel column: "verified" = PyPI release-file listing seen in static search
2026-12-29 (py3-none-any unless noted); "expected" = standard wheel
publishing for that project, not re-verified this prep. Either way the
execution gate is `--only-binary=:all:` — any no-wheel dependency fails
that item (rdagent precedent), no sdist exception without separate
approval. Size = estimated isolated-venv footprint from U1/U2 analogues,
not measured.

## Batch (20 artifacts, 59 records)
| Rank | Artifact | pip package | License | Rec/idxs (first) | Wheel | Est. venv | Smoke plan (synthetic, offline) |
|---|---|---|---|---|---|---|---|
| 60 | e2b-dev/e2b | e2b | Apache-2.0 | 2 / 8558 | expected py3 | 60–120MB | import + Sandbox class/config inspect; NO sandbox create (needs key/network) — import-only qualification |
| 61 | google/adk-python | google-adk | Apache-2.0 | 1 / 8434 | expected py3 | 200–450MB | construct Agent with dummy/no model; no LLM call, no keys |
| 62 | jax-ml/jax | jax | Apache-2.0 | 3 / 8441 | verified: jaxlib cp312 manylinux_2_27_x86_64, 83.4MB wheel | 350–600MB | CPU jit+grad on synthetic array; assert gradient value |
| 63 | microsoft/agent-framework | agent-framework | MIT | 1 / 8451 | verified py3-none-any (bundle metapackage over agent-framework-core) | 150–400MB | import + construct agent/workflow with stub; no Azure/OpenAI keys. install_hook=1 in clone → wheel-only mandatory |
| 64 | prefecthq/prefect | prefect | Apache-2.0 | 5 / 4914 | verified py3-none-any | 300–600MB | define @flow/@task, run ephemeral local on synthetic input; if it wants a server/API, construction-only qualification |
| 65 | py-why/dowhy | dowhy | MIT | 3 / 7930 | verified py3-none-any | 400–800MB | synthetic DAG + linear causal estimate; assert effect sign/magnitude band |
| 66 | py-why/econml | econml | MIT | 1 / 7931 | verified cp312 manylinux wheel | 600MB–1.1GB | LinearDML on synthetic data; assert CATE shape. Note dowhy/econml numpy pins conflict with each other — separate venvs already solve this |
| 68 | mlflow/mlflow | mlflow | Apache-2.0 | 12 / 4930 | verified py3-none-any (10.6MB wheel) | 500–900MB | local file-store tracking in tmp: log param/metric, read back; no server. install_hook=3 in clone (docs/typescript package.json) → wheel-only, never clone install |
| 74 | akfamily/akshare | akshare | MIT | 1 / 7825 | verified py3-none-any | 250–500MB | import + function-registry inspect; NO network data fetch (eval flags 42 in clone — import surface only) |
| 75 | assafelovic/gpt-researcher | gpt-researcher | Apache-2.0 | 1 / 8418 | verified py3-none-any | 300–700MB | import + config/researcher construction; no research run, no keys/search. install_hook=1 → wheel-only |
| 76 | feast-dev/feast | feast | Apache-2.0 | 10 / 5580 | expected py3 | 500MB–1.0GB | Entity/FeatureView definitions + FeatureStore construct on synthetic tmp repo; no apply/materialize to external store |
| 78 | letta-ai/letta | letta | Apache-2.0 | 1 / 8446 | verified manylinux_2_28_x86_64, 79.4MB wheel | 250–400MB | **Identity drift:** current PyPI `letta` is the Letta Code CLI (bundled Node runtime), NOT the Python SDK/server the queue entry implies. Smoke = `letta --help`/version only, no agent run; CLI-only qualification, does not prove stateful-agent/memory function. Swap candidate if Dà prefers: rank 104 agentscope (Apache-2.0, 1 rec) |
| 79 | pymc-devs/pymc | pymc | Apache-2.0 | 4 / 7933 | expected py3 + pytensor | 400–800MB | tiny synthetic model, prior-predictive/logp compile in tmp cache; no long MCMC |
| 95 | awslabs/gluonts | gluonts | Apache-2.0 | 1 / 7840 | expected py3 (base only, NO [torch] extra) | 400–900MB | ListDataset construction + transform on synthetic series; no estimator training if torch extra absent — dataset-layer qualification. Abort item if resolver pulls torch/CUDA |
| 96 | evidentlyai/evidently | evidently | Apache-2.0 | 1 / 7868 | expected py3 | 400–800MB | drift report on two synthetic dataframes, write JSON to tmp; assert metric present |
| 97 | microsoft/pyrit | pyrit | MIT | 2 / 8455 | verified py3-none-any (4.4MB wheel) | 400–900MB | import + construct target/scorer stubs offline; NO attack run against any real target, no keys |
| 98 | nvidia/garak | garak | Apache-2.0 | 3 / 8463 | verified py3-none-any (1.3MB wheel) | 500MB–1.2GB | import + probe-registry count / `--help`; NO scan of any target. Size risk: deps may pull torch/transformers — CPU-only resolution, abort item if venv would exceed ~1.5GB |
| 99 | systran/faster-whisper | faster-whisper | MIT | 2 / 8542 | expected manylinux (ctranslate2) | 200–450MB | import + WhisperModel/VAD-options class inspect; NO weights download — import-only qualification (mem0ai precedent) |
| 100 | treeverse/dvc | dvc | Apache-2.0 | 1 / 7962 | expected py3 | 200–450MB | `dvc init` + add synthetic file + status in tmp git repo; no remote. install_hook=2 in clone → wheel-only |
| 101 | zizmorcore/zizmor | zizmor | MIT | 4 / 7971 | expected manylinux (Rust wheel) | 40–90MB | run auditor on synthetic GitHub-Actions workflow YAML in tmp; assert finding/exit-code handling |

Estimated total venv footprint: **~7–13GB** (midpoint ~10GB) against 87G
free; cumulative activated venvs would be U1 8.0 + U2 6.1 + U3 ~10 ≈ 24GB,
inside the ULTRA-PROGRAM guardrails (report before +50GB cumulative, hard
stop review at 40G free — neither approached). Vet flags are typical for
agent/data frameworks (credential_access counts are env-var-name mentions
in clone text, e.g. agent-framework 338, mlflow 269, pyrit 210) — scrubbed
env is mandatory, as in U1/U2.

## Blockers / deferred (not in batch)
- **Proprietary:** mlfinlab (rank 14) — Hudson & Thames proprietary
  license, owner decision, unchanged. timesfm weights (U2 STOPPED) —
  3.0 weights non-commercial license, owner decision, unchanged.
- **No-wheel:** rdagent (U2 FAIL) — dep pandarallel publishes no wheel;
  sdist-exception decision still Dà's, not assumed here. Any U3 item whose
  resolver hits a no-wheel dep fails the same way.
- **Weights/GPU/runtime:** vllm (80) — GPU serving runtime, multi-GB
  CUDA/torch, no CPU-meaningful smoke; deferred to a runtime/GPU decision
  with the 15 partial-weights models. faster-whisper (99) is in-batch
  import-only precisely so no weights are downloaded. ollama/llama.cpp
  (85/89) binary+weights route, separate plan.
- **License-unclassified:** serena-agent (81, NOASSERTION), tigramite
  (102, none recorded), jupyterlab (103, none recorded in queue, 74
  records — worth a license verify before U4, it is the largest record
  flip left in pip range), plus U2-skipped crewai (53) / arize-phoenix
  (54, 57 records) present_unclassified and semgrep (52, LGPL-2.1,
  copyleft study-only per program rules), torch (51, duplicate-heavy —
  already present via neuralforecast CPU venv).
- **Identity drift:** letta (78) — see batch note; CLI-only qualification
  or swap for agentscope (104).
- **Never:** evilginx2 (phishing). Paperclip bundle malicious-pattern
  records (skills vet) — not pip, not here.
- Next after U3: ranks 102–115 pip (tigramite/jupyterlab license verify,
  agentscope, agentdojo, ortools, sec-edgar-downloader, mcp-use, pymoo)
  then binary-route wave (trivy/gitleaks/grype/syft/osv-scanner) with its
  own sandbox plan.

## Protocol ready to run on approval
Same as U1/U2: flagged-code inspection first; isolated venv per artifact
under `activated/<name>/`; TMPDIR on home disk (`ultra/tmp`, /tmp is
512MB tmpfs); wheel-only installs (`--only-binary=:all:`), pinned deps +
`requirements.lock.txt`; synthetic/offline smoke in no-network sandbox;
scrubbed env (no *_API_KEY etc.); no keys/orders/live trading; no weights
downloads; registry flip only on PASS, with qualifications recorded
(e2b/akshare/faster-whisper import-only, letta CLI-only, gluonts
dataset-layer, prefect construction-only if server-bound). 429 = hard
stop that provider. No GitHub writes, no Astra paths.

## Question for Dà (exact, relay verbatim)
The downloaded Pocket code for Wave U3 failed a system execution-risk check,
which means processing it (installing/building/running it, even in isolated
venvs with synthetic data, scrubbed env, and no keys or trading) can run code
and needs your explicit go-ahead for this batch: the next 20 Phase-1 pip
items after U2 listed in ultra/REPORT-ACTIVATION-WAVE-U3-PREP.md (e2b,
google-adk, jax, agent-framework, prefect, dowhy, econml, mlflow, akshare,
gpt-researcher, feast, letta, pymc, gluonts, evidently, pyrit, garak,
faster-whisper, dvc, zizmor). Go ahead with the isolated-venv activation +
sandboxed smoke tests for Wave U3?
