# Running a local forecast study

A clean checkout runs with Python 3.11+ and the standard library. Input is JSON, with no expressions, URLs, credentials or file-reading tools. Use `-` to read the argument object from stdin. Inspect a route with `python3 -IB pocket.py get research.block_gain` to see the schema, an example, its permission and its output fields.

```sh
python3 -IB pocket.py routes "delayed feedback"
python3 -IB pocket.py execute study.forecast_review - --plan < examples/forecast-review.json
python3 -IB pocket.py execute study.forecast_review - < examples/forecast-review.json
```

The example file is synthetic. Each row of predictions belongs to one model. Each column is a chronological forecast origin. The baseline must have been available at each origin. Supply the first published observations as feedback, plus the later revised observations as final targets. Delay is in whole observation steps, and rate is the inverse scale of absolute error. The tools do not independently verify timestamps supplied by a caller.

The workflow uses the first releases available by each prediction time to combine forecasts. It then compares the new series with the baseline under the initial and final observations. It estimates an interval on the final MAE gain and tests the best positive gain across the supplied panel plus the combined forecast. Each step has an input and result digest. Three separate outputs must agree on the combined forecast's final gain. The full example response is in [study.json](receipts/study.json).

## Working across the offline sets

With Node 22+ on PATH the same `serve` session also handles the 83 calculations listed in [the offline runtime](ULTRA-OFFLINE.md). Its review digest binds the route, component version, arguments and worker input digest. Execution must return the expected bundle and a validated output. The worker digest and the recomputed transport digest use their respective JSON number encodings. The specialized `mcp` server also offers batch and workflow commands. The research study runs without Node. See [combined replay evidence](receipts/combined.json).

## What each operation computes

| Route | Interpretation and constraints |
| --- | --- |
| `research.vintages` | Latest release known at each cutoff, per period, with the actual release timestamp. The period axis spans the supplied data. An unpublished cell is null. Publication on the cutoff is visible. Duplicate publication times for one period are refused. |
| `research.purged_folds` | Expanding walk-forward training sets. Every retained training label must arrive strictly before the first test origin minus the specified gap. The last test window may be short. Empty training is refused. |
| `research.event_overlap` | Average reciprocal concurrency over each half-open interval. Each event's weight equals its unique share of elapsed time divided by duration. The sum is a descriptive count and does not imply independence. |
| `research.delayed_pool` | Exponential weights on cumulative absolute loss through origin t minus delay. Missing feedback gives equal weights. Historical losses can slow response to a change. |
| `research.window_stack` | Fit each expert's correction to the baseline over the last complete window of visible labels. Select the best penalized fit and blend weight clipped to [0,1]. The penalty multiplies the squared correction energy. Use the baseline until the window fills or if no expert helps. Training ranges are half-open. |
| `research.revision_impact` | Compare baseline minus candidate absolute errors under both vintages. Strict sign reversals exclude ties. A positive gain favors the candidate. |
| `research.block_gain` | Paired MAE gain with a 95% equal-tailed percentile interval from seeded, circular moving blocks. Endpoints use nearest ranks. |
| `research.reality_check` | Compare the largest positive mean loss reduction with a centered joint block bootstrap. Use the same indices across all models, include a zero alternative and add one to the exceedance count and draw count. This is an unstudentized, one-sided family test. |
| `research.breach_clusters` | Frequency and first-order Markov independence likelihood ratios for a chronological 0/1 sequence. Nominal means the expected miss rate. A sparse table warns against asymptotic interpretation. |

Forecast scoring assumes aligned, previously generated out-of-sample predictions. Bootstrap results depend on the chosen block size, approximate stationarity and the supplied candidate set. A small p-value does not correct for unreported experiments or validate live use. No trade or external action is authorized.

## Local MCP

Use stdio with `python3 -I -B pocket.py serve`. Initialize with protocol 2025-03-26, 2025-06-18 or 2025-11-25, then send the initialized notification. The two tools are available only in this server process. A host may need additional permission to start local servers.

1. Call `pocket_discover` with `{"query":"publication dates"}` or `{"route":"research.vintages"}`.
2. Call `pocket_research` with `{"route":"research.event_overlap","arguments":{"start":[0,1,4],"end":[2,3,5]}}`. Check the returned status, operation and plan hash.
3. For authorized offline execution, send the same object with `mode` set to `execute`, the returned `plan_sha256`, an unused `request_id` and `execute_authorized` set to true. The server revalidates the plan, compares result digests and rejects a reused ID with changed inputs. A plan digest establishes identity, not consent.
4. The cache is limited to 64 receipts or 8 MB, whichever comes first. Restarting the server clears it. Only calculations without external effects use this cache. Do not assume exactly-once delivery across restarts.

Frames are limited to 512 KiB. Duplicate keys, nonfinite numbers, malformed replies and invalid plans fail closed. Local research also limits nesting, panel dimensions, resampling work and result size. A plan checks the declared schema and data relationships. An execution can still hit a runtime limit.

## Optional verified W08 adapter

Use the inner `portable/Pocket.zip` from W08 commit `908a0a8f30eec5ac5f744b39f6d214cc74fcef4e`. This source repository contains neither the archive nor any external dependencies. The only accepted SHA-256 is `29773b9d9cbec7ec42325de763709a3693409d14d01c714ee460f609e6d85027`. ZIP bytes are authenticated before parsing and the same bytes are used for temporary extraction. Other revisions require a new review and test pass. No environment scan, automatic download or activation occurs.

```sh
python3 -IB pocket.py --portable /path/to/portable/Pocket.zip doctor
python3 -IB pocket.py --portable /path/to/portable/Pocket.zip execute demand.fresh_batches '{"units":[5,0,3,4],"setup":9,"holding":2,"shelf_life":2}'
python3 -IB pocket.py --portable /path/to/portable/Pocket.zip --node /absolute/path/to/node serve
```

The bridge launches the known local MCP runtime with a fresh HOME and temporary directory, a fixed PATH and a 60-second deadline. Explicitly select a trusted Node 24+ binary if it is outside the system search path. Only the selected binary gets a temporary link. Some spreadsheet operations require it. Public entries can be inspected and planned, with execution denied. The bridge verifies scope, sequence, protocol and output checksums. These checks do not independently establish mathematical correctness.

The older optional `app/MCPLaunch.py` path is a different integration for an already vetted installation. Without `--portable`, the CLI can use it for legacy route listing or explicitly requested execution, including that installation's public reads. Keep the app location under trusted control. The research MCP interface never dispatches unknown names to that installation or starts an activated smoke.
