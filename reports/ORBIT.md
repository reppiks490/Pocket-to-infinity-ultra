# T-012 · Offline composition

The integration starts at main `40e3f87147aac02f4ae0dcc49da116c98266f04c` and preserves the prior research branch at `7991978329b7f8b8dba98089ec6a6a9998a73904`. The earlier branch-local registration was `c91d83044f8ed61a80130181e1a7385e883b91cf`. No shared registry, release or current site changes.

## Compatibility checkpoint

The updated queue reads the three U2 outcome files, the dated activation report and the frontier follow-up through the same pin checks as the original reports. It reconciles 17 reported passes across 107 records, one failed wheel dependency, one weights hold and one study-only outcome. It cross-checks all 50 frontier names and ranks. These are historical, not local execution receipts. See [snapshot](receipts/queue-summary.json). Earlier reports document the state of their own revisions.

`bash tests/verify.sh` passed all 155 inherited integration tests, 83 offline execution comparisons and 83 negative controls. `python3 -IBS pocket.py queue` requires no registry. The activation policy remains unchanged. The historical inventory in HANDOFF.md is retained for provenance.

At main 40e3f87, ACCESS.md has 280 contiguous chunk links out of 501. Issue #5 records the Astra T-001 claim. The first part downloaded into quarantine was 52,428,800 bytes and began with the Zstandard magic. Its observed SHA-256 was `42de51055bc235e21e3ea871df422037d929412478c3cf7af066e3840539cf90`. No matching new per-part manifest was available at that revision. The older 13-part manifest must not be applied to 501 parts. No extraction, activation or release occurred.

## Integrated release

The integration checkpoint is `8e30469c7b28cf8fa5c4ec5614a822ed822a77cc`. The final branch is `model/orbit/T-012`. The branch-local identifier T-011 was superseded when Sol2 registered that number on main. Orbit is registered at `435b5625ec49ef0b6cf4a3c63a4913b677601ddd` and claimed T-012 at `4735a1ea4b5892346265d4164c5f117d739d6aae`. This main revision includes six exact measurement tools added by another worker at `ac6f6991bfb91a462a7c1058a2b897037c8a91cf`. To merge independently, use the parent identities in the downloaded handoff, compare with your own branch and run the tests in an unused worktree. Preserve local data, the newer ACCESS.md and other task owners' entries.

```sh
git fetch origin main model/orbit/T-012
git diff --name-status 4735a1ea4b5892346265d4164c5f117d739d6aae origin/model/orbit/T-012
git worktree add --detach ../orbit-review origin/model/orbit/T-012
cd ../orbit-review
python3 -IBS pocket.py pilot counts
python3 -IBS pocket.py pilot find 'worst case decision with uncertain scenarios'
python3 -IBS pocket.py pilot describe decision.regret
python3 -IBS pocket.py pilot recipes
python3 -IBS pocket.py pilot prepare unit_report '{"value":"12.7","from_unit":"mm","to_unit":"in","places":4}' > work.json
python3 -IBS pocket.py pilot plan - < work.json
# Only after reviewing the plan and replacing HASH with its exact plan_sha256
python3 -IBS pocket.py pilot run - --approve HASH < work.json
```

### Composition and checks

Use `pilot serve` for the new stdio MCP surface. The old `serve` and `mcp` retain their protocols. Use a trusted absolute Python executable and script path. Pass `--portable /absolute/path/to/W08/portable/Pocket.zip --node /absolute/path/to/node` before `pilot` to attach the exact optional archive and its spreadsheet runtime. A host must allow local processes. No remote service is deployed.

1. `pocket_find` returns a small ranked list with matched terms. `pocket_contract` returns the selected schema and example. Sample output fields are hints observed on one run. Do not supply an example as caller data.
2. `pocket_recipe` lists templates when called without arguments. With a recipe name it returns missing inputs or a bound flow. [Inputs for all five](../examples/orbit-inputs.json) are synthetic. Templates produce a source-checked HTML brief, compare forecast errors from a CSV, estimate regret and information value, group CSV data, or convert exact measurements and read back an HTML table. See the [decision](ORBIT-DECISION.md) and [evidence](ORBIT-EVIDENCE.md) references.
3. Call `pocket_pipeline` with `{"flow":...}` to review. The compiler orders dependencies, checks known type mismatches, rejects cycles and resolves input fields. Unknown nested output types and domain constraints are checked at run time. A plan contains only local operation names and checks. No uploads, shells, activations, live markets, providers or registry calls can be expressed. A plan digest detects changed inputs, selectors and source versions. It does not authenticate a person.
4. Review before sending the identical flow with `mode="execute"`, its `plan_sha256`, `execute_authorized=true` and a new `request_id`. The host is responsible for real consent. Results are released only after all checks. The client can verify each digest with sorted, compact UTF-8 JSON and SHA-256. Worker files are rechecked before dispatch. Run from a trusted immutable checkout. This cannot defend against a compromised interpreter or active filesystem replacement.
5. The live process caches up to 32 responses or verified prefixes within 16 MB. The same ID and plan replay a result. A changed plan under that ID is rejected. After a failed step, an explicit retry with `resume=true` uses verified earlier outputs. A corrected request requires a fresh plan and ID. Eviction, process exit or a new CLI invocation loses the cache. No external side effects need rollback.

A workflow contains at most 16 steps and 500,000 bytes. Each step has `id`, `route`, `args` and optional `checks`. `{"$input":"csv"}` selects an input. `{"$from":"read","path":["table","rows"],"each":[0]}` projects column zero of each row. Paths use literal keys or zero-based indices. Escape data with reserved keys using `{"$literal":...}`. Checks support exact JSON, SHA-256, numeric intervals or a comparison to an earlier result within a specified tolerance. See [cross-engine error checking](../examples/orbit-forecast.json). Select a compact final projection with `return`. Maximum expanded argument size is 524,288 bytes, maximum per result 4 MB and intermediate total 8 MB. The 90-second budget uses an interval timer on a free POSIX main thread. Other hosts check elapsed time between steps and apply separate worker timeouts. Domain-specific limits may be tighter.

### Atlas and reproducible setup

Open Pocket-Atlas.html in the combined ZIP to explore the full locally indexed catalog and export JSON. Use `python3 -IBS pocket.py pilot atlas > Pocket-Atlas.html` for an inventory matching the current host. Atlas uses inline CSS and JS. It operates offline, including search, example forms, dependency wiring and export. Execution belongs to the local CLI or an authorized MCP host. The saved page reflects the machine that generated it. Recreate it after changing components. See [search and UI tests](ORBIT-SEARCH.md).

The new algorithms and orchestration use Python standard library only. Python 3.12 and 3.13 were tested on Linux. Existing JavaScript packs require Node 22+ on PATH and W08 spreadsheet operations require Node 24+. The [native pack guide](../portable_unified/README.md) documents Python document libraries and host programs. For the full native suite use a Python with python-docx, XlsxWriter, openpyxl, ReportLab and Pillow installed, together with Inkscape, FFmpeg and pdftotext. A separate optional UI test needs Playwright and Chromium. The legacy restore and sandbox tests additionally require Linux user/network namespaces, zstd, gzip, Bubblewrap and libseccomp. No new dependency was installed, bundled or licensed in this work. No third-party runtime is redistributed here. Prior source notices and licensing terms still apply. The repository grants no blanket right to redistribute downloaded software.

### Reconciliation and results

| Inventory | Count and evidence |
|---|---|
| Existing unified worker | [201 operations](receipts/native-201.json). All suites were rerun, including artifact checks. [Three prior tasks](receipts/native-tasks.json) completed. |
| Offline Node set | 83, with 76 identical route names in the unified worker. Seven additional names enter this inventory. Existing Node routing wins for the overlap. |
| Research branch | Nine calculations and one composed study. |
| New operations | 12 decision support and nine evidence operations. Some methods extend prior work, including matching, Pareto comparison, ranking and quotation verification. |
| Combined source | 239 IDs including one study. The five templates and MCP entry points add zero calculation IDs. |
| With W08 | 1,328 IDs including the study. Four overlapping names resolve to the source implementation. W08 contributes 1,089 additional local IDs. 293 public planning routes are excluded. [Reconciliation and stock example](receipts/orbit-portable.json). |
| W08 bridge | [1,386 plans and 1,093 local runs](receipts/w08.json) reproduce the checkpoint digest with no provider calls. 43 portable IDs lack complete published input schemas and rely on runtime checks. |

These are exact identifier counts, not a semantic uniqueness claim. Checks of the native, Node and W08 implementations are separate from end-to-end workflow tests. The [stdio trace](receipts/orbit-mcp.json) covers 114 example calls including the study, five recipes, three other workflows, 122 duplicate replays, four refusals and 491 tool calls. The [other 125 examples](receipts/orbit-native.json) run through the same planner and runner. Samples are synthetic inputs selected from the checked-in first-party verification suites and offline.describe results. Generated documents can differ at the byte level because of timestamps. Artifact contents also have separate independent native checks.

### Benchmark results

| Evaluation | Keyword top 1 | Pilot top 1 | Keyword top 3 | Pilot top 3 | Keyword / pilot median latency |
|---|---:|---:|---:|---:|---:|
| 239 IDs, 41 development prompts | 17 | 36 | 29 | 40 | 2.8 / 15.4 ms |
| 239 IDs, 16 later prompts | 6 | 12 | 8 | 12 | 6.4 / 22.2 ms |
| 1,328 IDs, 41 development prompts | 12 | 24 | 17 | 37 | 18.4 / 87.0 ms |
| 1,328 IDs, 16 later prompts | 5 | 9 | 8 | 12 | 20.5 / 55.7 ms |

Of four unsupported audit tasks, pilot abstained on three with 239 IDs and none with the larger catalog. Review candidates before use. The fixtures were written with knowledge of the catalog and are not a blind model trial. All timings vary by machine and load.

The [239-ID search comparison](receipts/search-239.json) and [1,328-ID comparison](receipts/search-1328.json) use the same prompts and nonexhaustive relevance labels. They measure retrieval, not general model intelligence. Increased recall costs extra time and the large catalog still suggests tools for some unsupported requests. On [96 seeded evidence tasks](receipts/evidence-96.json), complete lexical coverage under 161 characters increased from 37 to 96 trials using minimum cover and packing. Both use the same shortlist. Selection took more CPU time. This test does not establish factual accuracy. All comparisons used zero API calls.

### Release checks

All 229 Python tests passed on both [Python 3.12](receipts/qa-312.log) and [3.13](receipts/qa-313.log). The [Atlas check](receipts/atlas.log) exercised the composer at 390 and 1280 pixels with an offline browser, including duplicate-key and disconnected-reference controls. It used Chromium in a simulated viewport, not a physical phone. The [source input scan](receipts/skill.json) is static. No skill activation is inferred.

### Verify from the checkout

```sh
bash tests/verify.sh
python3 -IBS tests/check_orbit.py
python3 -IB tests/check_orbit_native.py
python3 -IB portable_unified/verify_unified.py
python3 -IB portable_tasks/verify_tasks.py
python3 -IBS pocket.py pilot catalog | python3 -IBS tests/benchmark_orbit_search.py -
python3 -IBS tests/test_orbit_evidence.py --benchmark
python3 -IB tests/test_orbit_search.py --atlas
python3 -IBS tests/check_portable.py /path/to/W08/portable/Pocket.zip /absolute/path/to/node
python3 -IBS tests/check_orbit_portable.py /path/to/W08/portable/Pocket.zip /absolute/path/to/node
```

Use `-IB` for suites that import installed Python packages. See the [snapshot check](receipts/snapshot-280.json) and [chunk inspection guide](ORBIT-PARTS.md). Transfer links are excluded from handoff ZIPs. No full archive claim, public release or local body activation is implied. The repository transfer and any activation remain separate tasks. Next owner is the project integrator for code review and merge. Astra retains the T-001 transfer.
