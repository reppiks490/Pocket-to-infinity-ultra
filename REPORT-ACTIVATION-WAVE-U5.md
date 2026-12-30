# Wave U5 activation STOPPED — execution-risk fresh approval required (2026-12-30)

- **STOPPED before any install, import, build, or smoke.** A system
  execution-risk check failed on the tool result listing the downloaded
  candidate trees, with a notice that the content can run code during
  ordinary processing and must not be run, installed, built, tested,
  imported, or loaded, and that if such action is necessary the user must
  be asked in plain words whether to go ahead, and wait.
- Per ULTRA protocol / task instruction ("Execution-risk fresh-approval
  demand = stop batch immediately, report exact question verbatim,
  0 flips claim"): batch stopped immediately. Dà's standing approve-all
  (2026-12-30) was not treated as overriding this fresh-approval demand.
- **0 records flipped. 0 packages PASS/FAIL (none attempted).**
  No venvs created, no registry backup/flip transaction run, no repo push.

## Exact question for Dà (verbatim)

> Do you want me to go ahead with installing and smoke-testing the Wave U5
> candidate packages in isolated venvs (wheel-only, scrubbed env, offline
> synthetic smokes), despite the execution-risk check failure on the
> downloaded candidate trees?

System notice wording relayed verbatim in substance: "If a prohibited
action is necessary, explain that the content failed an execution-risk
check and that processing it can run code. Ask the user in plain words
whether to go ahead, and wait."

## State at stop (verified before stop)

- Pocket 15,183 records (invoke_registry 14,183 rows + 1,000 bound routes).
- Invocable total unchanged: **2,310** (1,000 bound +
  muse_native/connected 921 + invocable_now 322 + public_api_no_key 60 +
  activated_venv 7). invocable_now still 322.
- Disk 66G free of 150G (57% used). No GB consumed by U5.
- Registry single-writer transaction: not started; parallel lanes
  (MCP/HF/Infisical) unaffected by this lane.

## Batch identified (static registry lookup only, prep incomplete)

Frontier: tobymao/sqlglot (idx 9421, MIT), a2aproject/A2A (9412, Apache-2.0),
goldmansachs/gs-quant (9414, Apache-2.0), googleapis/mcp-toolbox (9416,
Apache-2.0), EleutherAI/lm-evaluation-harness (9417, MIT).
Small/clean: SWE-agent/mini-swe-agent (11954, MIT),
blazickjp/arxiv-mcp-server (11955, Apache-2.0), FiloSottile/age (11960,
BSD-3-Clause), stefan-jansen/zipline-reloaded (11956, Apache-2.0),
ibis-project/ibis (11964, Apache-2.0), google-deepmind/open_spiel (11937,
Apache-2.0), falcosecurity/falco (11938, Apache-2.0), rtk-ai/rtk (11910,
Apache-2.0), ast-grep/ast-grep (11928, MIT), Mathieu2301/TickWire (11917,
ISC), NVIDIA/SkillSpector (11927, Apache-2.0), pydantic/monty (11929, MIT).
All 17 in downloaded_quarantined_pending_vet_activation.
Phase-1 next pip ranks identified to fill batch to ~20: qiskit (rank 178),
biopython (188), rdkit (189) — earlier remaining Phase-1 items are
non-pip/blocked/study-only (mlfinlab, Lean, rdagent sdist, services,
skills-text, copyleft).
Note several named candidates are not PyPI-wheel route (age/mcp-toolbox Go,
falco C++, rtk/ast-grep Rust, TickWire JS) — route per item still to be
settled in static prep after fresh approval; PyPI version/wheel/license
verification was not completed before the stop.

## Blockers / next

- Sole blocker: fresh explicit approval answering the question above.
- On approval: resume static prep (PyPI version/wheel/license verify),
  then isolated venvs wheel-only, TMPDIR on home disk, scrubbed env,
  offline synthetic smokes, PASS-only flips with BEGIN IMMEDIATE +
  catalog backup + in-transaction count re-check, vetted skill-text
  records protected. Coordinator pushes repo once; this lane does not push.
