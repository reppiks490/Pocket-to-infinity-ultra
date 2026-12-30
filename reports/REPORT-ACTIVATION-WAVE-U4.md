# Wave U4 activation EXECUTED (2026-12-30, Dà approve-all 07:50 CT; daily-lane run 09:43 CT)

- **20/20 PASS**, isolated venvs, wheel-only pinned installs, scrubbed env,
  sandboxed offline synthetic smokes. Venvs total 5.50GB. Disk 66G free of 150G.
- **36 records flipped** downloaded_quarantined -> invocable_now (286 -> 322);
  3 vetted crewai skill-text records protected, not overwritten.
  Backup ultra/catalog-pre-u4-flip-backup.sqlite; flip ultra/flip_registry_u4.py.
- Invocable total **2,274 -> 2,310** (1,000 bound + muse_native/connected 921 +
  invocable_now 322 + public_api 60 + activated_venv 7). Pocket 15,183 records.
- Verified pocket.py invoke 8628 (SymPy) --run exit 0.

## Items (pinned, venv GB, qualification)
agentdojo 0.1.35 (0.245, import-inspect), ortools 9.15.6755 (0.255, CP-SAT solve),
sec-edgar-downloader 5.1.0 (0.038, construction, ticker fetch mocked offline —
real constructor fetches SEC mapping), mcp-use 1.7.1 (0.149, offline construction),
pymoo 0.6.2.1 (0.358, NSGA2), crewai 1.15.56 (0.665, offline construction, MIT tree),
checkov 3.4.20 (0.247, offline IaC scan), snyk-agent-scan 0.7.5 (0.120, inspect-only),
perspective-python 5.13.1 (0.073, Table/view), 10xgraph 1.0.0 (0.054, import-inspect),
arviz 1.4.0 (0.326, InferenceData+summary), diffusers 0.44.0 (0.983 incl.
torch==2.9.1+cpu wheel from PyTorch CPU index, scheduler only, no weights),
locust 2.49.0 (0.084, construction), CausalPy 0.9.0 (0.826, import-inspect),
sympy 1.14.0 (0.104, symbolic), meltano 4.5.0 (0.149, import in sandbox; CLI
--version verified outside sandbox, psutil parent-PID fails in sandbox),
dash 4.5.2 (0.159, WSGI), geopandas 1.2.1 (0.319, geometry),
mujoco 4.2.0 (0.175, physics stepping), astropy 8.0.3 (0.169, units/coords).

## Smoke fixes during wave (API drift, not package failures)
perspective Table() -> perspective.table(); arviz from_dict(posterior=) ->
from_dict({"posterior": ...}); sec-edgar constructor network fetch mocked;
meltano sandbox psutil artifact noted above; diffusers needs torch>=2.6
(CPU wheel added). pymoo initial venv was an interrupted shell, rebuilt.

Detail: ultra/wave-u4-lane{A,B,C,D}.json, ultra/wave-u4-run.log,
ultra/activate_u4.py. Next: frontier activation candidates
(sqlglot/A2A/gs-quant/mcp-toolbox/lm-eval), Phase-1 next ranks, free keys (+87),
T-001 Releases before 2027-01-01 expiry. Decisions unchanged: sdist exceptions
(rdagent/dvc/gpt-researcher/pyrit), timesfm/mlfinlab/phoenix, GPU items.
