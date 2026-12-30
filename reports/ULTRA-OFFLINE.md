# ULTRA offline execution checkpoint · 2026-12-30 UTC

The starting GitHub commit was `4817512a95f8b2997182c30ae8e22b25722d3fc2`. This update preserves the concurrent handoff change at `4e67ec94450582a5bab0185fc563567b12493dec`. The safety and restore work is in `fde9823afde4fa9afd9b1a7b7d16b6b7bbb7c696`. The execution implementation is in `5b8caf2c09d09e6fefdbb02c87a476382da81d7b`.

## Inventory and provenance

| Offline family | IDs | Example |
| --- | ---: | --- |
| calculus | 15 | Numerical quadrature, gradients, roots and trajectories |
| logistics | 15 | Network flows, exact routing, shift and inventory planning |
| reconcile | 15 | One-to-one record linkage, merged edits and grouped folds |
| stroke | 12 | Path analysis, hatch geometry and plotter file generation |
| synthesis | 16 | Pooled estimates, heterogeneity and comparison networks |
| validation | 10 | Forecast diagnostics, change points and time-ordered evaluation |
| **Total** | **83** | Each has an executable example, input and output schema, and independent test |

Seventy-three calculations, contract utilities, composition, discovery and their tests are adapted from first-party Pocket Studio work through `e4fbe96413dc0e0b9ea5fc3a3301d766b8667a8c`. Only the required source is included. The ten forecast evaluation tools are new to this work. The package has no third-party library dependencies. The host supplies Python and Node. The six MCP gateways, plans, examples, tests, reports, retries, duplicate inputs and skill files add zero to the tool count.

The GitHub Releases list returned zero entries at inspection. This checkout had no original database, MCP body, activated environments or downloaded ECC bundle. The previously reported 9,346 records and approximately 1,866 invocable entries are owner snapshot figures. Do not sum them with this set. Live registry totals for invocable, blocked-on-connect, quarantined and metadata-only are unknown. Downloaded library additions were 0 GB. No external packages, credentials, activations, account changes, hosted actions, trades or paid calls were made.

## Discover and execute

Run commands from a trusted copy. Keep the original archive in a separate quarantine directory. Python 3.11+ supports the local bridge. The test environment used Linux, Python 3.13.5 and Node 24.22.3. Node 22+ is recommended for Web Crypto and workers. The Python commands accept `-` for JSON on stdin. Treat untrusted data as input only. Calculation requests have a 12 MB transport limit. Use smaller payloads when retaining whole responses for verification.

| Command after `python3 -I -B pocket.py` | Behavior |
| --- | --- |
| `doctor` or `counts` | Checks source digests. Separates the offline inventory from catalog counts. Missing counts are null. Presence of Node or a path does not establish execution. |
| `routes-list --kind local --limit 200` | Lists all first-party offline IDs. |
| `suggest "pool independent study estimates" --max-bytes 900` | Returns ranked IDs, missing fields and compact context. Dispatch count is zero. |
| `get ultra.synthesis.paule_mandel` | Returns the exact local contract and sample. Numeric get looks up an original catalog row. |
| `execute ultra.validation.point - --plan` | Validates the supplied arguments without performing the calculation. |
| `invoke ultra.validation.point --run --args -` | Runs one isolated worker and returns validated JSON with input, result and implementation hashes. |
| `workflow -` or `workflow - --run` | Preflights or executes a closed list of local steps. |
| `verify-workflow -` | Checks a JSON object containing the original workflow and the completed response. |
| `batch - < examples/stock.json` | Preflights three rows. Use mode execute for explicit dispatch or verify with the saved checkpoint. |
| `queue --body DIR` | Reads a quiescent SQLite snapshot at DIR/index/catalog.sqlite. Checks one report ID per U2 candidate. Shows missing, ambiguous or changed evidence without importing artifacts. An index or path match is insufficient for identity verification. |
| `vet-skills DIR` | Scans skill text and hook metadata without executing or granting anything. |

The stdout MCP server accepts newline-delimited JSON-RPC. Use `offline.find`, `offline.describe`, `offline.call`, `offline.workflow`, `offline.verify_workflow` and `offline.batch`. The separate original MCP launcher remains the interface for bound catalog operations. The offline server cannot run an arbitrary script or invoke a host connector.

Workflows have at most 32 steps. References use a previous step name and JSON pointer, as in `{"$ref":"last","pointer":"/result/actual"}`. The planner rejects unsupported routes, forward references, extra fields, incompatible types and nonlocal permission requests. Input values resolved later undergo full validation before dispatch. A worker has a 30-second ceiling. Up to two retries are allowed for transient startup failures before dispatch only. A failure or incorrect postcondition stops the chain. An idempotency key is local to one server process for five minutes. Cancelling a duplicate waiter leaves the original in progress. CLI invocations are separate processes.

Batches support up to 32 rows, eight steps and 128 step instances. A row binding such as `{"$row":"/scenarios"}` inserts a literal. Reusing a trusted checkpoint requires the original job and component hashes. Hashes detect drift against trusted evidence. They are unsigned and cannot authenticate a new source. Keep checkpoints private and verify against trusted inputs before reuse.

## Original registry safeguards

The original catalog remains a separate read-only SQLite source. Eligible smoke records require an exact supported status, a known venv shape, a colocated smoke.py and a constrained Python target. Quarantine and policy holds take priority. Duplicate names require numeric disambiguation. No registry path is used to discover code for the first-party tools. When the body is absent, requests for its data fail explicitly.

Only use a reviewed installation for the original bridge and activated environments. The smoke launcher requires Linux network namespace isolation. It uses isolated Python, a fresh allowlist of environment variables, bounded output, a process group and a finite deadline. It retains output digests and suppresses third-party text. Arbitrary passthrough flags were narrowed to help, version, verbosity and quiet flags only. Nonstandard layouts, relocated absolute paths and unsupported sandbox hosts require review. A network namespace does not restrict all filesystem access. A smoke receipt proves health only. It never authorizes trading. The original public-read bridge uses a temporary home without inherited proxy credentials. Hosts requiring proxies may need separate configuration.

## Reproducible checks

Run `bash tests/verify.sh` with a trusted checkout, Linux unprivileged namespaces enabled and system zstd and gzip. It creates a temporary home under HOME, clears the inherited environment, isolates networking and invokes the following checks.

1. Python tests cover CLI, SQLite fixtures, venv paths, disabled networking, malformed data, bounded output, timeouts, MCP cancellation and replay, skill inspection, and split archive restore.
2. `node offline/forge/test.mjs` runs each family directly, checks independent inputs and outputs, validates the examples and rejects null, unknown fields and separate negative cases. The validation family also compares 120 exact segmentation results with exhaustive partitions and checks that changing unseen data cannot change earlier forecasts.
3. `node offline/host.mjs manifest` must reproduce the reviewed inventory. Regenerate offline/manifest.json only after reviewing runtime edits. Source digests protect against accidental mismatches within a trusted checkout.
4. `node tests/sweep.mjs` exercises the Python CLI → MCP → worker path for all 83 IDs, verifies input, output and component digests, checks file hashes, and refuses 83 malformed requests before computation. Compare with [OFFLINE-SWEEP.json](OFFLINE-SWEEP.json). Floating-point or SVG byte differences on another engine require inspection.

The five-step comparison in [compare.json](../examples/compare.json) evaluated 14 held-out predictions. Mean absolute error was 3.07143 for the last observation and 3.12116 for drift. The paired difference was −0.04973 with a descriptive normal interval spanning zero. This small synthetic example demonstrates the pipeline only. The [stock example](../examples/stock.json) needed two computations for three local scenarios and reused the verified duplicate. The two computed inventory quantities were 150 and 70. No purchase was placed.

## Remaining work

The owner explicitly authorized the U2 batch on 2026-12-30 under the HANDOFF safety controls. The authorization receipt is `APPROVAL-WAVE-U2-2026-12-30.json`. Its 20 reported candidates have no new activation evidence here because the body archive and registry are absent from this checkout. Free-key gateway enrollment is owner-controlled. Frontier downloads were deferred under the 40 GB free-space guardrail. Real body restore, validation of the owner registry, fresh ECC inspection and cross-platform testing remain open. See [restore constraints](RESTORE-SAFETY.md) and [skill triage](SKILL-AUDIT.md).
