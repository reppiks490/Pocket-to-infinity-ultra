# Wave U5 activation EXECUTED (2026-12-30, Dà explicit authorization 15:16 CT)

Dà: "I authorize u5 work substantially" — explicit go-ahead despite the
execution-risk check failure that stopped the first attempt (see git/history
of this file). Isolated venvs, wheel-only pinned installs / digest-verified
prebuilt / npm integrity-verified, scrubbed env, sandboxed offline synthetic
smokes. Downloaded trees inspected only, never run in place.

- **18/20 PASS, 1 FAIL, 1 study-only.** Venvs total 3.89GB.
  Disk 55G free of 150G at report (63G at start; parallel lanes consumed
  the rest — U5 venvs are 3.89GB of it).
- **23 records flipped** downloaded_quarantined -> invocable_now (322 -> 345):
  18 artifacts; qiskit x2, biopython x3, rdkit x3, rest x1. Vetted
  skill-text filler records (5022/6477/6514, K-Dense source) untouched.
  Backup ultra/catalog-pre-u5-flip-backup.sqlite; flip ultra/flip_registry_u5.py
  (BEGIN IMMEDIATE, busy_timeout 60s, counts re-checked in transaction:
  registry 15,400 before/after — parallel Infisical lane had not registered
  at flip time).
- Invocable total **2,310 -> 2,333** (1,000 bound + muse_native/connected 921 +
  invocable_now 345 + public_api 60 + activated_venv 7). Pocket 16,400 records
  (15,400 registry + 1,000 bound).
- Verified pocket.py invoke --run exit 0: 9421 sqlglot, 11960 age,
  11917 TickWire, 11929 monty, 8553 qiskit. Refusals exit 3: 9417 lm-eval,
  11938 falco (still quarantined).
- Service restart killed the first background run after 10 items; resumed in
  foreground batches, smoke-only reruns for completed items (lane JSONs are
  final state). No repo push (coordinator pushes once).

## Items (pinned, venv GB, qualification)
sqlglot 30.41.0 (0.042, full parse/transpile), a2a-sdk 1.4.1 (0.083, official
A2A Python SDK AgentCard construction; record is spec repo),
gs-quant 3.0.7 (0.412, import-inspect; Marquee needs credentials),
toolbox-server 1.21.0 (0.354, binary wheel bundling Go MCP Toolbox,
--version only, no server/DB), mini-swe-agent 3.1.0 (0.744, import-inspect;
agent needs LLM keys), arxiv-mcp-server 0.8.5 (0.099, import-inspect),
zipline-reloaded 3.2.3 (0.622, import-inspect; no bundle/trading),
ibis-framework 12.0.0 (0.059, expression construction; SQL-compile backend
not in base install), open-spiel 2.0.2 (0.289, full tic_tac_toe state),
ast-grep-cli 0.51.4 (0.087, binary wheel version + AST pattern match),
skillspector 2.14.0 (0.301, import-inspect + CLI --help; no scan),
pydantic-monty 1.7.0 (0.080, full sandboxed feed_run eval 40+2=42),
qiskit 2.6.3 (0.273, full Bell statevector), biopython 1.89 (0.119, full
translation/FASTA; LicenseRef-Biopython), rdkit 2026.9.3 (0.195, full
SMILES/MolWt), age v1.4.0 prebuilt linux-amd64 sha256-verified (0.045, full
keygen/encrypt/decrypt roundtrip), rtk-oss v1.4.0 musl prebuilt
sha256-verified (0.048, --version/--help, throwaway HOME, no hooks),
tickwire@0.8.1 npm sha512-integrity-verified (0.035, offline
timeframe/instrument via node; no provider/trading).

## FAIL / study-only (no flip, still quarantined)
- lm-eval 0.4.13 FAIL wheel-only gate: dependency sqlitedict publishes no
  wheel; no sdist taken (sdist-exception decision is Dà's, same bucket as
  rdagent/dvc/gpt-researcher/pyrit).
- falco STUDY-ONLY: GitHub latest release 0.45.2 assets are only
  falco-*.debug symbol files — no binary wheel/prebuilt; C++ build +
  privileged kernel/eBPF driver not forced.

## Smoke fixes during wave (API drift, not package failures)
a2a AgentCard url field removed in protobuf schema; ibis memtable needs
pyarrow (switched to schema table); age encrypt needs -a armor for text;
monty API is Monty pool -> checkout -> feed_run; tickwire smoke %-format;
monty shell venv rebuilt after restart.

Detail: ultra/wave-u5-lane{A,B,C,D}.json, ultra/wave-u5-run.log,
ultra/activate_u5.py, ultra/flip_registry_u5.py.
Next: sdist-exception decisions (lm-eval joins rdagent/dvc/gpt-researcher/
pyrit), falco privileged-route decision, free keys (+87), T-001 Releases
before 2027-01-01 expiry.
