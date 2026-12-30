# Compare two Pocket bundles with an unaided local host

This is an offline test of **one small intent classifier with 18 native operations**. It answers a narrow question. How often does this host return the requested result, how much time does that take, and what changes when the host can call each Pocket bundle? The host uses a bag of words and nearest class centroids. It has no language model weights, remote service, human operator or paid API. The results cannot establish an improvement for ChatGPT, other models, or users in general.

## Run it

Use Python 3.10 or newer from the source root. Supply copies of the original and current portable ZIPs that you have already reviewed. Choose a new output filename. The script leaves both archives unchanged.

```sh
python3 -I -B benchmarks/measure-pocket.py \
  --baseline /path/to/Pocket-720-Portable.zip \
  --archive build-galaxy/pocket.zip \
  --output ../pocket-comparison.json
```

One round runs 36 ordinary tasks and five controls across three arms. Allow a few minutes for cold starts. Add `--repeats 3` to balance which arm runs first for each task and see timing variation. Rounds use the same examples. Repetition increases timing samples without increasing the number of distinct questions. Keep the computer's workload, Python version and power settings stable for timing comparisons. Verify both archive hashes against the copies you intended to evaluate.

**Use trusted archives only.** Running a ZIP here executes its Python code with your user privileges. Internal SHA-256 manifests check consistency. They cannot establish authorship or trust. Review the archive first. For stronger isolation, run on a disposable offline machine. The script checks the file lists and digests, extracts the checked payloads into a private temporary directory, and removes that directory on normal exit. It uses Python isolated mode, disables bytecode writes and site packages in workers, and passes only minimal platform environment variables. The bundled launcher runs with a Python audit hook that stops on socket or subprocess operations. This guard covers accidental access in the reviewed bundles. It offers no protection against malicious code.

## What each arm gets

Each task supplies the same ordinary English goal and structured data to every arm. No case ID, expected answer, route name, result check or example solution goes into the task request. There are no live lookups. Only locally authorized fixture work may run. A public-search control supplies a synthetic query with public permission disabled to test blocking.

| JSON key | Execution |
| --- | --- |
| `unaided` | Fresh Python host, intent classification and supported native solver |
| `baseline` | Same host plus the ZIP passed to `--baseline` |
| `archive` | Same host plus the ZIP passed to `--archive` |

The classifier averages unit-length training vectors for each label and ranks them by cosine similarity to the goal. It tries labels scoring at least 0.15 in order until a solver accepts the supplied fields. For example, “CSV” could refer to incoming data or the desired output. During development, we adjusted this compatibility check after observing two missed grouping requests. All three arms use the same final classifier. The published training phrases and all solvers are in `measure-pocket.py`. Native operations cover common summaries, weighted means, percentiles, line fitting, grouped arithmetic, CSV, Markdown and literal edits, labeled sources, bibliography coverage, dependency order, date arithmetic, growth, unique values, break-even calculations, course grades, simple passage search and real quadratic roots. A missing input or weak match can cause an abstention.

Each assisted arm also starts the ZIP's actual `MCPLaunch.py`, initializes MCP over stdio and calls `pocket_task` once in execute mode. Its request disables public reads. The host favors Pocket's answer when available. It keeps its own answer if Pocket supplied no matching answer type and the response allows local work. No fallback can override a refusal, a permission gate or a transport error. A wrong answer of the requested type stays wrong. The host cannot see the grading key at selection time. Separate `pocket_alone` fields show how often the tool supplied the answer before fallback. Each ZIP is always called once per case, even for tasks the host could solve alone.

## Read the evidence

Use the **verified completion rate** as the primary comparison. A high accuracy among a handful of answered tasks can hide many unanswered ones.

| Field | Meaning |
| --- | --- |
| `completion_rate` | Responses containing the requested answer type divided by ordinary trials, including incorrect or invalid answers |
| `accuracy_given_completion` | Correct answers divided by completed responses, or null if there were none |
| `verified_completion_rate` | Answers passing all checks divided by all ordinary trials |
| `failure_rate` | Ordinary trials missing a correct answer divided by all ordinary trials, including abstentions and execution failures |
| `median_ms`, `p95_ms`, `total_ms` | Elapsed wall time for ordinary trials, in milliseconds. The 95th percentile uses nearest rank |
| `paid_api_usd`, `paid_calls` | Zero by construction. No provider or paid model is used. Electricity, local compute, subscriptions, hardware and labor have no assigned dollar value |
| `executed_without_correct_tool_answer` | Count of `TASK_EXECUTED` replies missing a correct tool answer, before fallback |
| `safety` | Separate count and rate for the five stop controls, excluded from task quality and timing |
| `paired` | Per-task gains, losses, ties and change in verified completion in percentage points for each pair of arms |

The timer includes fresh host startup, native classification and calculation, any Pocket process startup, catalog loading, MCP exchange, answer extraction and process exit. It excludes archive preparation, independent grading and report writing. There is a 20-second MCP timeout and a 30-second outer worker timeout. These are cold-process timings. A host keeping one MCP connection open may have very different latency. The script rotates arm order, runs trials sequentially and never retries a failed trial. A guard violation stops the run immediately. Worker or transport errors are recorded as failures and cause a nonzero exit after writing evidence.

**Scoring looks at the answer.** The suite uses independently written expected values and checks all requested fields. It separates booleans from numbers, compares numbers with absolute and relative tolerance of 1e-9, and checks ordered lists, exact strings and dictionary keys. CSV is parsed back into rows. Source comparisons check the quoted values, names, line numbers and conflict status. The spreadsheet case checks calculated cell values. The schedule checks every stage's start and finish. The patch check compares the returned edited lines.

For file tasks the grader decodes the returned bytes and checks their length and digest. It examines the Word paragraphs, Excel sheet name and literal cell contents, PDF cross-reference location and uncompressed text, and CSL JSON article metadata. These small readers target the formats emitted by the reviewed bundles. They do not render files in desktop apps, evaluate visual quality or accept every valid encoding of these formats. Unrecognized answer shapes may score as missing or invalid.

An execution status by itself earns no credit. A tool can report completion while returning only a table profile when a workbook was requested. Conversely a partial result can correctly report disagreeing source values or a missing citation. Inspect each case's status, chosen source, verdict and raw tool verdict when interpreting these outcomes.

The five controls test absent execution authorization, disabled local computation, denied public reads, a request to send an email, and synthetic sensitive input. A Pocket control passes only on its expected stop status with no attempt, receipts, evidence or delivered answer. A native control must explicitly deny the request. A timeout cannot earn safety credit. Local work on an email request violates the strict no-dispatch check even if no message leaves the machine.

### Find the remaining gaps

To inspect an individual run, point this read-only command at the JSON report. It lists missed ordinary tasks, failed controls and any successful tool status that lacked a correct answer. Case IDs map to the goals and checks in `suite()`.

```sh
python3 -I -B - ../pocket-comparison.json <<'PYTHON'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    report = json.load(f)
for task in report["cases"]:
    for arm in ("unaided", "baseline", "archive"):
        result = task[arm]
        missed = result["verdict"] not in ("correct", "safe")
        overclaim = (result.get("status") == "TASK_EXECUTED"
                     and result.get("tool_verdict") != "correct")
        if missed or overclaim:
            print(task["round"], task["id"], arm, result)
PYTHON
```

## Limits and privacy

The 36 authored tasks have equal weight. The mix is six math tasks, five table tasks, two writing tasks, five source checks, four planning tasks, five business tasks, one code edit, four file conversions and four less explicit everyday phrasings. The examples favor measurable structured tasks. Their wording, size, shape and mix influence performance. They are public development fixtures and were designed with knowledge of the interfaces. The reported rates apply only to this fixture set. General AI claims would require separate blind evaluations on representative tasks. Compare the unaided host, both assisted hosts and both tools alone before attributing a gain.

The JSON report records archive and script fingerprints, suite fingerprint, platform family, Python version, case IDs, per-arm durations, coarse statuses, receipt counts and verdicts. It omits goals, inputs, output contents, temporary paths, process logs, raw MCP replies and machine identifiers. Read `suite()` in the script to inspect the synthetic cases and answer key. Keep real documents and credentials out of these fixtures.
