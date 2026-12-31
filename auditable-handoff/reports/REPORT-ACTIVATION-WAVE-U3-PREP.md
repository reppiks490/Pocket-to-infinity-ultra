# Pocket Wave U3 activation — STATIC PREP ONLY, pending fresh explicit approval (2026-12-29)

## Status
Static review only. NO code was installed, built, imported, or executed.
Verification = queue file `ultra/phase1-activation-queue.jsonl` (255 ranked
artifacts), read-only registry query (`index/catalog.sqlite`, mode=ro), and
PyPI JSON metadata reads (pypi.org/pypi/<pkg>/json) on 2026-12-29.
Context: U2 executed 17/20 PASS (rdagent FAIL no-wheel, timesfm weights
license held, barter-rs study-only), invocable 1,954, Pocket 9,376.
Host: Python 3.12.3, x86_64, disk 72G free of 150G at prep time.
Supersedes the unverified draft at `ultra/REPORT-ACTIVATION-WAVE-U3-PREP.md`
(that draft kept letta/garak and counted 59 flips; see corrections below).

## Selection rule
Rank order from rank 60 (U2 ended at rank 59 dagster), pip route only,
skipping: already-activated duplicates (67 yfinance, 77 financedatabase),
GPU/weights runtime (80 vllm), copyleft (81 serena-agent — PyPI now shows
GPL-3.0-or-later, not merely NOASSERTION), and non-pip routes (binary
69–70/82–85/89, repo-code 71–72/88/90–91, js 73/87/92, skills-text 86,
service 93–94). Two evidence-based swaps out, next eligible in:
- **78 letta OUT** — identity drift verified: current PyPI `letta` 0.34.12
  is "Letta Code: stateful agents in your terminal" (bundled-runtime CLI,
  manylinux_2_28 wheel, zero Python deps), not the Python SDK/server the
  queue entry implies. CLI-only qualification proves little; deferred.
- **98 garak OUT** — PyPI deps require `torch>=2.13` + transformers +
  datasets + langchain: multi-GB, CUDA-pull risk on a CPU smoke, low
  Icarus benefit. Deferred to a size/runtime decision, not silently run.
- **103 jupyterlab IN** — queue license was unrecorded; PyPI verifies
  BSD-3-Clause, py3-none-any wheel, 74 records (45 quarantined).
- **104 agentscope IN** — Apache-2.0, py3-none-any wheel.

Result: 20 artifacts, ranks 60–104, 130 registry records touched, of which
**79 are clean quarantined flips** if all pass. The other 51
(prefect 4, mlflow 9, feast 9, jupyterlab 29) are already
`vetted_data_only_*`/`vetted_metadata_only` skill-text records and must NOT
be overwritten to invocable_now — flip only the quarantined idxs per item.
All batch licenses permissive (MIT/Apache-2.0/BSD-3) per PyPI; no
proprietary/copyleft item in batch. Wheel column verified from PyPI
release files for cp312/linux-x86_64 (py3-none-any unless noted).
Execution gate remains `--only-binary=:all:`: any no-wheel dependency
fails that item (rdagent precedent), no sdist exception without separate
approval. Venv sizes are estimates from U1/U2 analogues, not measured.

## Batch (20 artifacts, 130 records, 79 clean flips)
| Rank | Artifact | pip pkg (PyPI ver) | License (PyPI) | Rec (quarantined) / first idx | Wheel verified | Est. venv | Smoke plan (synthetic, offline) / qualification |
|---|---|---|---|---|---|---|---|
| 60 | e2b-dev/e2b | e2b 2.68.1 | MIT (queue said Apache) | 2 (2) / 8558 | py3-none-any | 60–120MB | import + Sandbox class/config inspect; NO sandbox create — needs E2B key + network. Import-only qualification |
| 61 | google/adk-python | google-adk 2.17.1 | Apache-2.0 | 1 (1) / 8434 | py3-none-any | 200–450MB | construct Agent with dummy/no model; no LLM call, no keys |
| 62 | jax-ml/jax | jax 0.12.2 (+jaxlib) | Apache-2.0 | 3 (3) / 8441 | py3-none-any + jaxlib cp312 manylinux_2_27_x86_64 | 350–600MB | CPU jit+grad on synthetic array; assert gradient value |
| 63 | microsoft/agent-framework | agent-framework 1.29.0 | MIT | 1 (1) / 8451 | py3-none-any (metapackage over agent-framework-core[all]) | 150–400MB | import + construct agent/workflow with stub; no Azure/OpenAI keys. install_hook=1 in clone → wheel-only mandatory |
| 64 | prefecthq/prefect | prefect 3.9.9 | Apache-2.0 | 5 (1) / 7927 | py3-none-any | 300–600MB | @flow/@task ephemeral local run on synthetic input; construction-only if it demands a server/API |
| 65 | py-why/dowhy | dowhy 0.14 | MIT | 3 (3) / 7930 | py3-none-any | 400–800MB | synthetic DAG + linear causal estimate; assert effect sign/band |
| 66 | py-why/econml | econml 0.17.1 | MIT | 1 (1) / 7931 | cp312 manylinux x86_64 | 600MB–1.1GB | LinearDML on synthetic data; assert CATE shape (separate venv avoids dowhy numpy-pin conflict) |
| 68 | mlflow/mlflow | mlflow 3.19.0 | Apache-2.0 | 12 (3) / 7904 | py3-none-any | 500–900MB | local file-store tracking in tmp: log param/metric, read back; no server. install_hook=3 in clone → wheel-only, never clone install |
| 74 | akfamily/akshare | akshare 1.21.2 | MIT | 1 (1) / 7825 | py3-none-any | 250–500MB | import + function-registry inspect; NO network data fetch (eval flags 42 in clone). Import-only qualification |
| 75 | assafelovic/gpt-researcher | gpt-researcher 0.17.0 | MIT (queue said Apache) | 1 (1) / 8418 | py3-none-any | 300–700MB | import + config/researcher construction; no research run, no LLM/search keys. install_hook=1 → wheel-only |
| 76 | feast-dev/feast | feast 0.69.0 | Apache-2.0 | 10 (1) / 7869 | py3-none-any (dep mmh3 needs cp312 wheel — resolver gate) | 500MB–1.0GB | Entity/FeatureView definitions + FeatureStore construct on synthetic tmp repo; no apply/materialize to external store |
| 79 | pymc-devs/pymc | pymc 6.5.1 | Apache-2.0 | 4 (4) / 7933 | py3-none-any (+pytensor) | 400–800MB | tiny synthetic model, prior-predictive/logp compile in tmp cache; no long MCMC |
| 95 | awslabs/gluonts | gluonts 0.17.0 | Apache-2.0 | 1 (1) / 7840 | py3-none-any; base deps only (numpy/pandas/pydantic — no torch unless [torch] extra) | 400–900MB | ListDataset construction + transform on synthetic series; dataset-layer qualification, no estimator training. Abort item if resolver pulls torch/CUDA |
| 96 | evidentlyai/evidently | evidently 0.7.23 | Apache-2.0 | 1 (1) / 7868 | py3-none-any | 400–800MB | drift report on two synthetic dataframes, JSON to tmp; assert metric present |
| 97 | microsoft/pyrit | pyrit 1.2.1 | MIT | 2 (2) / 8455 | py3-none-any | 400–900MB | import + construct target/scorer stubs offline; NO attack run against any real target, no keys |
| 99 | systran/faster-whisper | faster-whisper 1.2.1 | MIT | 2 (2) / 8542 | py3-none-any (ctranslate2 dep wheel — resolver gate) | 200–450MB | import + WhisperModel/VAD-options class inspect; NO weights download. Import-only qualification (mem0ai precedent) |
| 100 | treeverse/dvc | dvc 3.68.0 | Apache-2.0 | 1 (1) / 7962 | py3-none-any | 200–450MB | `dvc init` + add synthetic file + status in tmp git repo; no remote. install_hook=2 in clone → wheel-only |
| 101 | zizmorcore/zizmor | zizmor 1.34.0 | MIT | 4 (4) / 7971 | py3-none-manylinux_2_28_x86_64 (Rust wheel, no deps) | 40–90MB | run auditor on synthetic GitHub-Actions workflow YAML in tmp; assert finding/exit-code handling |
| 103 | jupyterlab (PyPI) | jupyterlab 4.7.0 | BSD-3-Clause (queue: unrecorded) | 74 (45) / 4798 | py3-none-any | 300–600MB | `jupyter lab --version` + extension-list / server-app construction in tmp config dir; NO server exposed, no notebook execution of untrusted code |
| 104 | agentscope-ai/agentscope | agentscope 2.0.13 | Apache-2.0 | 1 (1) / 8413 | py3-none-any | 300–700MB | import + construct agent with dummy model; no LLM keys. install_hook=1 in clone → wheel-only |

Estimated total venv footprint **~6–12GB** against 72G free; cumulative
activated venvs U1 8.0 + U2 6.1 + U3 ~9 ≈ 23GB, inside guardrails (report
before +50GB cumulative; hard-stop review at 40G free — neither approached,
but disk fell 87G→72G during parallel frontier downloads, so re-check
before execution). Credential-access vet flags are env-var-name mentions in
clone text (agent-framework 338, mlflow 269, pyrit 210, google-adk 209) —
scrubbed env mandatory, as in U1/U2. Keys needed for real use (not for
smokes): e2b, google-adk, agent-framework, gpt-researcher, pyrit,
agentscope (LLM/provider keys); akshare needs network for data.

## Blockers / deferred (not in batch)
- **Proprietary / source-available:** mlfinlab (14, Hudson & Thames
  proprietary) and timesfm 3.0 weights (non-commercial) — owner decisions,
  unchanged. arize-phoenix (54, 57 records) — PyPI license **Elastic-2.0**
  (source-available, not OSI); 13 quarantined + 1 injection-flagged record.
  Owner decision, not a silent flip.
- **Copyleft (study-only per program rules):** semgrep (52, LGPL-2.1-or-later
  verified), serena-agent (81, GPL-3.0-or-later verified), tigramite (102,
  GPL-3.0-or-later verified).
- **License still unclassified:** crewai (53) — PyPI license field blank,
  queue present_unclassified; verify repo LICENSE before any batch.
- **No-wheel:** rdagent (U2 FAIL) — dep pandarallel publishes no wheel;
  sdist-exception decision still Dà's. Any U3 item hitting a no-wheel dep
  (watch feast→mmh3, faster-whisper→ctranslate2, pymc→pytensor) fails the
  same way.
- **Weights/GPU/runtime:** vllm (80) GPU serving runtime, garak (98)
  torch/transformers tree, letta (78) identity drift, ollama/llama.cpp
  (85/89) binary+weights — separate runtime decisions. faster-whisper is
  in-batch import-only precisely so no weights download.
- **Never:** evilginx2 (phishing). Paperclip malicious-pattern records —
  not pip, not here.
- Next after U3: ranks 111–115 pip (agentdojo, ortools,
  sec-edgar-downloader, mcp-use, pymoo) + crewai license verify, then
  binary-route wave (trivy/gitleaks/grype/syft/osv-scanner) with its own
  sandbox plan.

## Protocol ready to run on approval
Same as U1/U2: flagged-code inspection first; isolated venv per artifact
under `activated/<name>/`; TMPDIR on home disk (`ultra/tmp`, /tmp is
512MB tmpfs); wheel-only installs (`--only-binary=:all:`), pinned deps +
`requirements.lock.txt`; synthetic/offline smoke in no-network sandbox;
scrubbed env (no *_API_KEY etc.); no keys/orders/live trading; no weights
downloads; registry flip only on PASS and only for quarantined idxs, with
qualifications recorded (e2b/akshare/faster-whisper import-only, gluonts
dataset-layer, prefect construction-only if server-bound). 429 = hard stop
that provider. No GitHub writes, no Astra paths.

## Question for Dà (exact, relay verbatim)
The downloaded Pocket code for Wave U3 failed a system execution-risk check,
which means processing it (installing/building/running it, even in isolated
venvs with synthetic data, scrubbed env, and no keys or trading) can run code
and needs your explicit go-ahead for this batch: the next 20 Phase-1 pip
items after U2 listed in REPORT-ACTIVATION-WAVE-U3-PREP.md (e2b, google-adk,
jax, agent-framework, prefect, dowhy, econml, mlflow, akshare,
gpt-researcher, feast, pymc, gluonts, evidently, pyrit, faster-whisper, dvc,
zizmor, jupyterlab, agentscope). Go ahead with the isolated-venv activation +
sandboxed smoke tests for Wave U3?
