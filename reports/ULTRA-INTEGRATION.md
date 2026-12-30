# ULTRA integration · 2026-12-30

This historical report covers the earlier 7991978 integration. For the current release, new example inventory, U2 outcomes and test receipts see [T-012](ORBIT.md).

## Starting revisions and integration

The initial GitHub checkout was `4817512a95f8b2997182c30ae8e22b25722d3fc2`. This integration includes the concurrent handoff revision `4e67ec94450582a5bab0185fc563567b12493dec` and the independent invocation work `d48523edcb1fc7851300fb00ca4256bdbf420ad6`. It also preserves the concurrent SQLite URI regression checks from `c7c2c3f1faef2175c22bbf5efe6648a4f93b4ff6`. The Python rows helper and CLI use the same read-only URI handling. All upstream branches retain their original history. The integration branch is `codex/ultra-research-runtime`.

The first verified integration was `3c6465afe904a76d948d63a488322da507d6acc1`. A follow-up incorporates search limits from `ebc9018ab9d9cb3a3e273d38325a7cb2a896d06b` and JSON argument validation from `3083803f1ebb662d896c9e6d931973d465391fe8`. The search CLI accepts 0 through 1,000 results. A zero limit avoids opening the database. MCP and route discovery retain the tighter 1 through 100 page size. Malformed or non-object argument JSON returns exit 2 before the CLI opens an optional portable ZIP or dispatches an MCP call.

The next checkpoint joins `6ae8fba44b0d465722f35972a2091b0cf1410d0e` with main at `d30885696f23abf1211669cf86f540d6bcd985e0`. Main supplied the 83 Node calculations, specialized MCP and workflow commands, body readiness, static audit and archive checks. The unified CLI retains these entry points. The restricted sandbox in `ultra/invoke.py` handles registry execution. `activation.py` classifies records only. The historic skill instructions are available at the pinned main revision. The current skill documents the integrated commands and current permission boundary.

For a clean integration, fetch the branch and inspect the compare view against your current main. Preserve local modifications in a separate worktree. The invocation tests now use the public CLI with temporary SQLite records. Keep the new `ultra/` Python modules together with `pocket.py`. Run all tests from a trusted source checkout before merging. No command here requires deployment or modifying an existing body.

```sh
git fetch origin main codex/ultra-research-runtime
git log -1 --format='%H %P %s' origin/codex/ultra-research-runtime
git diff --name-status d30885696f23abf1211669cf86f540d6bcd985e0 origin/codex/ultra-research-runtime
python3 -IBS -m unittest discover -s tests -v
python3 -IBS pocket.py doctor
python3 -IBS pocket.py queue
```

## What changed in the queue

1. **U2** stays quarantined. The dated report identifies five frontier and fifteen Phase 1 candidates. The read-only queue cross-checks four pinned reports. The package and license review and the separate execution-risk approval are still required. No U2 code was obtained, executed or activated.
2. **Gateway eligibility** lists four services and 87 potential tools. No enrollment, key capture, entitlement assumption, paid call or new invocation claim. Stop on 429. See [queue result](receipts/queue-summary.json).
3. **Invocation** integrates Bubblewrap with a mandatory syscall filter, exact status and package checks, time, output and file limits, and digest-only receipts. Registry inspection has no execution side effects. Missing, stale, denied and ambiguous entries fail closed. The original real-world smoke receipts predate this boundary. A clean source checkout can now perform useful work before the body arrives.
4. **Frontier** reconciles the 50 ranked entries, including 20 previously recorded quarantines. Of 30 remaining, 25 lack verified licensing, one is study-only and four require verification before reuse. The current disk was below the program's 40 GiB stop threshold. No bulk retrieval or installation took place. No new third-party artifact bytes were added.
5. **Skill review** inspects untrusted local files, records evidence by line and rule and compares verified inventories. It never grants activation. The actual revised project skill was reviewed. The external ECC artifact was unavailable. The synthetic scale case exercised 1,062 files containing 931 unique skill texts.
6. **Portable operation** adds nine locally implemented operations, one composed workflow, an offline MCP server, a verified W08 bridge, read-only registry diagnostics and a fail-closed restore path for compatible local split archives. Review [archive constraints](RESTORE.md) before exporting venv links. The script will not activate restored software.

## Evidence and limits

| Evidence | Result |
| --- | --- |
| Python 3.12.14 and 3.13.5, Linux x86-64 | Same 155 tests passed on each, no skips. See [3.12](receipts/qa-312.log) and [3.13](receipts/qa-313.log). |
| Clean clone | Nine Python routes and one workflow. With Node 22+, 83 additional IDs from main. [Example output](receipts/study.json) and [doctor](receipts/doctor.json). |
| Shared MCP | [92 calculations and one workflow](receipts/combined.json) with example inputs, explicit plan review and 93 duplicate request replays over stdio. |
| Offline controls | [83 executions and 83 refused requests](OFFLINE-SWEEP.json) reproduced the per-route ledger. |
| Optional W08 replay | [1,386 plans and 1,093 executed local examples](receipts/w08.json). No public reads executed. |
| Skill scan | [One complete project skill](receipts/skill.json) with two contextual references. No activation. |
| Registry | Tested read-only database snapshots with real temporary SQLite files. The Muse body was unavailable. No live registry count claimed. |
| Restore | Thirty-one tests on local synthetic split archives. No published release was visible. Real archive totals, per-artifact hashes and restored venv compatibility remain unknown. |

Research uses the standard library only. Sandbox checks used Bubblewrap 0.12.0 and libseccomp.so.2 on Linux. Archive checks used zstd 1.5.7. Spreadsheet replay used an explicitly selected host Node 24.22.3. No packages were installed or vendored. No new third-party licenses are required by the first-party additions. External runtimes and the optional W08 package retain their own notices and terms.

The combined MCP inventory has 92 calculation IDs, including a known overlap between `research.purged_folds` and `ultra.validation.purge`. With Node and the exact optional W08 package attached, the combined server registers 1,185 local calculation IDs (83 + 9 + 1,093), 293 plan-only public IDs and one workflow. The W08 replay used the pinned bridge separately. These totals measure identifiers only. Cross-catalog semantic uniqueness has not been audited against the unavailable Muse registry. The workflow, repetitions, smoke scripts, references, states and MCP methods count as zero additional calculations. Historical Muse counts do not enter this total.

## Paired measurements

These are deterministic simulated forecast panels. Every expert's prediction was generated before scoring. Each series contains 48 origins and three experts. Evaluation uses revised targets. Feedback uses only the labels available at the specified delay. The measurements describe these generators and do not measure trading profitability, a live data provider or general language-model performance.

- [First experiment](receipts/forecast-81599.json), seed 81599. All 64 studies completed with zero API charges. Mean absolute error fell from 1.775 for equal weighting to 1.705 for cumulative delayed weighting. The latter won only 25 panels. Performance deteriorated after a change of best expert. All 3,072 publication-time queries returned the expected initial release. The median fixed calculation took 0.022 ms and the full study including bootstraps took 10.625 ms.
- [Follow-up](receipts/rolling-94118.json), fresh seed 94118 using the same four scenario families. The first study motivated the rolling method. Its window was eight observations, its penalty 0.5 and its feedback delay two. All 128 panels completed at zero API cost. It won 75 comparisons with fixed weighting. This second experiment measures forecast methods without the bootstrap study.

| Scenario | Equal MAE | Cumulative MAE | Rolling MAE |
| --- | ---: | ---: | ---: |
| Stable specialist | 2.048 | 1.308 | 1.448 |
| Switch halfway | 2.163 | 2.444 | 1.699 |
| Equally strong | 0.927 | 0.929 | 0.963 |
| Rapid rotation | 2.063 | 2.179 | 2.123 |
| Overall | 1.800 | 1.715 | 1.558 |
| Median time in ms | 0.014 | 0.545 | 0.704 |

Equal weighting is still preferable in the last two scenario families. The workflow keeps cumulative weighting explicit. Select the separate rolling operation only after validation on representative histories.

## Repeat the measurements

```sh
python3 -IBS tests/research_benchmark.py
python3 -IBS tests/rolling_benchmark.py
python3 -IBS pocket.py execute study.forecast_review - < examples/forecast-review.json
python3 -IBS pocket.py review-skills skill
bash tests/verify.sh
python3 -IBS tests/check_combined.py
python3 -IBS tests/check_portable.py /path/to/portable/Pocket.zip /absolute/path/to/node
```

The Linux verification script requires Node 22+, gzip, zstd, Bubblewrap, libseccomp and user and network namespace support. The combined sweep requires Node 22+. Only the final command requires the optional package. The replay compares normalized input digests between plan and execution, validates result digests and reports a combined digest. This checks message handling and execution, not every mathematical formula independently. Timings, free disk space, time-dependent outputs and version-dependent numerical details can vary.
