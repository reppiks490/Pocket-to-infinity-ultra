# Pocket Wave U3 activation — EXECUTED (2026-12-30, Dà approved 07:50 CT "I approve it all")

## Result: 17/20 PASS, 75 records flipped invocable, 51 skill-text records protected
Pocket 9,421 records. Invocable **1,954 → 2,029** (1,000 bound routes +
286 invocable_now + 7 activated_venv + 676 muse-native/connected +
60 public-API). Disk **53G free** of 150G (59G at start; U3 venvs ~8.4GB).
Registry backup `ultra/catalog-pre-u3-backup.sqlite`; flip script
`ultra/flip_registry_u3.py`; lane results `ultra/wave-u3-lane{A,B,C,D}.json`;
runners `ultra/activate_u3_lane{A,B,C,D}.py`.

Protocol: isolated venv per package under `activated/<dir>/`, pinned PyPI
`pip install --only-binary=:all: --no-cache-dir`, scrubbed env (no
*_API_KEY/*_TOKEN/*_SECRET), `requirements.lock.txt` freeze, synthetic/
offline smoke via `/opt/hatch/bin/run-sandboxed`, no keys/network/orders/
live trading/weights. Registry flip PASS-only and quarantined-only:
75 flipped (expected 79 minus 4 records on 3 FAILs); 51 vetted
skill-text records (prefect 4, mlflow 9, feast 9, jupyterlab 29) NOT
overwritten, verified in flip output.

## PASS (17)
| Package | Pinned | Venv | Flips | Smoke evidence / qualification |
|---|---|---|---|---|
| e2b | e2b==2.68.1 | 64M | 2 | Sandbox class inspect; import-only, no sandbox create (key+network) |
| google-adk | google-adk==2.17.1 | 130M | 1 | Agent constructed no-model offline; no LLM call |
| jax | jax==0.12.2 | 424M | 3 | CPU jit sum(x^2)=14.0 grad=[2,4,6] asserted |
| agent-framework | agent-framework==1.29.0 | 1.2G | 1 | Agent constructed with stub client; no keys/call |
| prefect | prefect==3.9.9 | 246M | 1 | Ephemeral local @flow/@task result 42 (telemetry DNS failed in sandbox, flow completed) |
| dowhy | dowhy==0.14 | 1.2G | 3 | Synthetic DAG true 2.0 estimated 1.9894 |
| econml | econml==0.17.1 | 674M | 1 | LinearDML CATE shape (800,) corr_true 0.9992 |
| mlflow | mlflow==3.19.0 | 849M | 3 | Local file-store log param/metric + read-back, no server |
| akshare | akshare==1.21.2 | 324M | 1 | 1,020 public names / 999 callables; import-only, no fetch |
| feast | feast==0.69.0 | 676M | 1 | Entity/FeatureView + FeatureStore construct synthetic repo; +duckdb/ibis extra deps (dask/psutil sandbox issue), mmh3 wheel OK |
| pymc | pymc==6.5.1 | 580M | 4 | Prior-predictive compile + logp -0.918939; no MCMC |
| gluonts | gluonts==0.17.0 | 186M | 1 | ListDataset + transform; dataset-layer only, torch guard clean (+packaging undeclared dep) |
| evidently | evidently==0.7.23 | 996M | 1 | DataDriftPreset report drift asserted (+pandas<3 pin, legacy breaks on pandas 3) |
| faster-whisper | faster-whisper==1.2.1 | 413M | 2 | WhisperModel/VadOptions inspect; import-only, no weights |
| zizmor | zizmor==1.34.0 | 54M | 4 | Offline audit synthetic workflow: template-injection + unpinned-uses findings, rc14 handled |
| jupyterlab | jupyterlab==4.7.0 | 231M | 45 | `jupyter lab --version` 4.7.0 + labextension list OK; no server |
| agentscope | agentscope==2.0.13 | 316M | 1 | Agent + dummy ChatModelBase reply() exercised offline |

## FAIL (3) — wheel-only gate, no sdist workaround, blockers recorded in registry
- **treeverse/dvc 3.68.0** — hydra-core requires antlr4-python3-runtime
  (==4.9.*/==4.8), no wheel published. 1 record stays quarantined.
- **assafelovic/gpt-researcher 0.17.0** — requires docopt>=0.6.2, no wheel.
  1 record stays quarantined.
- **microsoft/PyRIT 1.2.1** — requires ecoji>=0.1.1, no wheel.
  2 records stay quarantined.
Sdist-exception decision for these (and rdagent) remains Dà's; not taken silently.

## Verification
- `pocket.py invoke --run` PASS exit 0 samples: idx 8441 (jax), 7971
  (zizmor), 8558 (e2b), 8105 (jupyterlab flipped record).
- Refusals verified: idx 7962 (dvc), 8418 (gpt-researcher), 8455 (pyrit)
  — "not activated/invocable; refusing to run quarantined/blocked item"
  with exact FAIL blocker. Protected idx 4798 (jupyterlab vetted
  skill-text) also refuses, as designed.
- Flip counts: invocable_now 211 → 286 (+75); protected_total 51 exact.

## Next queue
U4: agentdojo/ortools/sec-edgar-downloader/mcp-use/pymoo + crewai LICENSE
verify, binary-route wave (trivy/gitleaks/grype/syft/osv-scanner),
frontier wave 4, new-horizons ranks 15-50, sampled-bundle flips,
Dà free keys (+87 tools). Owner decisions unchanged: timesfm weights,
mlfinlab, rdagent/dvc/gpt-researcher/pyrit sdist exceptions,
arize-phoenix Elastic-2.0. evilginx2 never.
