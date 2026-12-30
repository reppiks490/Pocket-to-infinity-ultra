# Pocket Wave U2 activation — BLOCKED pending fresh explicit approval (2026-12-29)

## Status
Static verification only. NO downloaded code was installed, built, imported,
or executed in this wave. A system execution-risk check on the context-file
read prohibited running/installing/building/testing/importing the downloaded
content without asking Dà plainly and waiting, and the U2 task protocol says:
stop that batch and relay the exact question — do not bypass. Registry
statuses are unchanged; GB added: 0; disk still 118G free of 150G.

Note the tension for the parent agent: the task brief states Dà explicitly
approved isolated-venv activation + sandboxed smokes (as executed in Wave 1 /
U1), but the execution-risk check in this session still demands fresh
explicit approval for this batch. That approval must come from Dà in chat
before any install/run step.

## Verified present (frontier clean five, no substitutions needed)
All five are in `references/installed/frontier/` and in the registry
(idx 9327–9346), status `downloaded_quarantined_pending_vet_activation`:

| Repo | Registry idx | License | Vet flags (shell/eval/network/cred/hooks) | Planned route |
|---|---|---|---|---|
| atilaahmettaner/tradingmcp | 9346 | MIT | 0/0/47/56/0 | isolated venv; offline tool-list/construction smoke; no keys, no live quotes/orders |
| TauricResearch/TradingAgents | 9327 | Apache-2.0 | 8/26/8/1395/3 | isolated venv; construct graph/config offline with stubbed/no LLM; credential-env harvesting risk → scrubbed env mandatory |
| virattt/ai-hedge-fund | 9332 | MIT | 7/0/28/186/0 | isolated venv; import + offline agent/portfolio construction on synthetic data; no keys/orders |
| google-research/timesfm | 9344 | Apache-2.0 | 7/22/3/64/2 | isolated venv; check weights size/license first — if weights >10GB or license unclear, stop that item for owner decision; synthetic-series forecast smoke only if weights pass |
| barter-rs/barter-rs | 9345 | MIT | 41/0/172/57/0 | Rust: assess published binary/crate first; do not force a source build — study-only verdict acceptable |

## Planned Phase-1 pip additions (ranked queue, next pip-route items)
From `ultra/phase1-activation-queue.jsonl`, skipping U1-activated, blocked
(mlfinlab proprietary — owner decision; evilginx2 phishing — never), and
non-pip routes (MCP servers js-python rank 16, Lean .NET 17, uv binary 23,
ABIDES/MBP-10 repo-code 24–25, QuestDB service 26). Target total batch 20
(5 frontier + 15 below), in rank order:

| Rank | Artifact | pip package | License | Records/idxs (first) | Notes |
|---|---|---|---|---|---|
| 22 | microsoft/rd-agent | rdagent | MIT | 2 / 5254, 7901 | heavy; offline import/config smoke, no LLM keys |
| 29 | nixtla/neuralforecast | neuralforecast | Apache-2.0 | 1 / 7910 | torch-heavy; synthetic-series smoke |
| 30 | stanfordnlp/dspy | dspy | MIT | 3 / 8486, 8584, 8651 | offline dummy-LM smoke, no keys |
| 31 | microsoft/autogen | autogen-agentchat | present_unclassified — verify LICENSE first | 1 / 7899 | offline agent construction |
| 36 | apache/datafusion | datafusion | Apache-2.0 | 5 / 4746… | synthetic table query smoke |
| 37 | scipy/scipy | scipy | BSD-3-Clause | 1 / 8629 | numeric smoke |
| 38 | unit8co/darts | darts | Apache-2.0 | 1 / 7964 | synthetic-series smoke |
| 41 | mem0ai/mem0 | mem0ai | Apache-2.0 | 73 / 5222… | install_hook=1 → wheel-only; scrubbed env; offline construction |
| 43 | aider-ai/aider | aider-chat | Apache-2.0 | 2 / 7823, 8416 | import/version smoke only; no LLM keys, no repo edits |
| 45 | apache/arrow | pyarrow | Apache-2.0 | 2 / 6507, 7831 | synthetic table smoke |
| 46 | astral-sh/ruff | ruff | MIT | 9 / 4756… | lint synthetic snippet smoke |
| 47 | browser-use/browser-use | browser-use | MIT | 2 / 8423, 8530 | import/construction only; no browser, no keys |
| 49 | getzep/graphiti | graphiti-core | Apache-2.0 | 1 / 7871 | offline construction; no graph DB/LLM keys |
| 50 | huggingface/smolagents | smolagents | Apache-2.0 | 1 / 8437 | offline dummy-model agent smoke |
| 59 | dagster-io/dagster | dagster | Apache-2.0 | 2 / 5351, 7855 | synthetic asset/job smoke (ranks 51–58 skipped: torch duplicate-heavy, semgrep LGPL, crewai/phoenix license-unclassified, repo-code/service/js routes) |

## Registry-flip mechanism (inspected, same as U1 — not run)
`ultra/flip_registry_u1.py`: updates `index/catalog.sqlite` table
`invoke_registry` — `invoke_status='invocable_now'`, `entrypoint` JSON
{python: activated/<dir>/venv/bin/python, smoke: activated/<dir>/smoke.py,
lockfile: activated/<dir>/requirements.lock.txt, wave, smoke_evidence},
`blocker` = activation constraints text. U2 will follow the same pattern
(wave "ULTRA-U2"), flipping only PASS items. Current registry (read-only
check): 8,346 invoke_registry rows; invocable_now 104,
invocable_now_activated_venv 7, quarantined 3,104. No records flipped in U2 yet.

## Protocol ready to run on approval
Per item: flagged-code inspection first; isolated venv under
`activated/<name>/`; TMPDIR on home disk (`ultra/tmp`, /tmp is 512MB tmpfs);
wheel-only installs where possible (`--only-binary=:all:`), pinned deps +
`requirements.lock.txt`; synthetic/offline smoke in no-network sandbox;
scrubbed env (no *_API_KEY etc.); no keys/orders/live trading; registry flip
only on pass. barter-rs: published binary/crate or study-only, no forced
build. timesfm: weights >10GB or unclear license = stop item, owner decision.
429 = hard stop that provider. No GitHub writes, no Astra paths.

## Question for Dà (exact, relay verbatim)
The downloaded Pocket code for Wave U2 failed a system execution-risk check,
which means processing it (installing/building/running it, even in isolated
venvs with synthetic data, scrubbed env, and no keys or trading) can run code
and needs your explicit go-ahead for this batch: the frontier five
(tradingmcp, TradingAgents, ai-hedge-fund, timesfm, barter-rs) plus the next
15 Phase-1 pip items listed in REPORT-ACTIVATION-WAVE-U2.md. Go ahead with
the isolated-venv activation + sandboxed smoke tests for Wave U2?

## EXECUTED 2026-12-29 evening (Dà approved 20:50 CT)
17/20 artifacts PASS, registry flipped 107 records to invocable_now.
PASS: tradingmcp 1.0.0, TradingAgents 1.0.4 (TypeScript, npm ci --ignore-scripts + tsc build, cli --help smoke),
ai-hedge-fund aihf 2.7.2 (local tree; PyPI ai-hedge-fund is a different package, not used),
neuralforecast 3.4.1 (CPU torch 2.9.1+cpu), dspy 3.5.1, autogen-agentchat 0.7.5,
datafusion 56.0.0, scipy 1.18.1, darts 0.48.1 (no torch), mem0ai 2.2.1 (import+config only;
Memory() unproven offline), pyarrow 27.0.0, ruff 0.17.8, aider-chat 0.86.2, browser-use 1.0.12,
graphiti-core 1.0.1, smolagents 1.26.2, dagster 1.13.35.
FAIL: rdagent — wheel-only impossible, dep pandarallel publishes no wheel; not installed.
STOPPED owner decision: timesfm — 3.0 weights non-commercial license; weights not downloaded.
Study-only: barter-rs — crates.io only, no binary, no forced Rust build.
Records flipped by artifact: mem0ai 73, ruff 9, datafusion 5, dspy 3, aider/browser-use/pyarrow/dagster 2 each,
rest 1 each = 107. Registry invocable_now 104 -> 211.
Invoke verified live via pocket.py invoke --run exit 0: 9346, 9327, 9332, 7910, 8629, 5222, 4756, 8437.
Refusals exit 3 verified: 9344 timesfm, 9345 barter-rs.
Disk 89G -> 87G free of 150G; activated U2 dirs ~6.1GB.
Lane results: ultra/wave-u2-lane{A,B,C}.json; flip: ultra/flip_registry_u2.py; db backup ultra/catalog-pre-u2-backup.sqlite.
