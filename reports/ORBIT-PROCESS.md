# Offline process analysis in Pocket

Use this when you have ordered events grouped by case, such as support tickets, parcels or document approvals. The source stays in the local runtime or in an open Atlas page. There is no telemetry, provider credential or hosted calculation.

## Try a nine-event example

```sh
python3 -IBS pocket.py pilot atlas > atlas.html
python3 -IBS pocket.py pilot describe process.align
python3 -IBS pocket.py pilot plan - < examples/orbit-process-review.json
```

Open the Atlas HTML in a browser that permits local documents. Select **On device**, then **Analyze event log**. For your own log, paste a CSV, choose **Read columns**, review the mapping and choose an expected path, a branching model or observation alone. Saving the workflow includes the mapped data. Saving a report captures the selected case and leaves out form fields. Neither export is a redaction tool.

For a local replay, plan the exact workflow, read the operations and invoke `python3 -IBS pocket.py pilot run - --approve HASH --request-id review1 < pocket-workflow.json` only after checking that plan. Use the actual plan digest instead of HASH. For MCP, start `python3 -IBS pocket.py pilot serve`. Bind `process_review` or `process_observe` with `pocket_recipe` and use the existing plan, approval and execution steps in [Orbit](ORBIT.md).

The sample takes 30 cumulative case-seconds, with 15 seconds active and 15 seconds waiting. Peak occupancy is three cases. Of the three cases, C follows Open → Review → Close. A has an extra Review. B goes straight to Close and waits eight seconds between events. With unit edit costs the global minimum is two. The suggestions refer back to source rows and never edit the input.

## What is calculated

| Input or question | Operations in the `process` group | Meaning |
| --- | --- | --- |
| Import and discover | `build_log`, `variants`, `transitions` | Preserve rows, rank complete paths and count adjacent starts with case support. |
| Where does time go? | `case_time`, `wait_hotspots`, `work_in_progress` | Merge active intervals, attribute uncovered gaps to boundary records, integrate the number of open cases over time. |
| What overlaps? | `resource_load`, `parallel_tasks`, `handover` | Measure shared-resource overlap, intersect intervals within a case and describe changes in who does the work. |
| Which cases get stuck? | `rework`, `funnel`, `response_audit`, `elapsed_target` | Count repeats, scan ordered milestones, match triggers to responses in FIFO order and bound breaches when cases remain open. |
| What changes? | `next_activity`, `variant_shift` | Estimate next activities using supported suffixes and attribute differences in path distributions between two cohorts. |
| Does the process conform? | `discover_model`, `first_deviation`, `align` | Merge equivalent suffixes of a finite trace language, identify the first departure and compute optimal insertion and removal witnesses. |

A machine has an `initial` state, a list of `accepting` states and `transitions` of the form `[source, activity, target]`. A source must have a unique target for each activity. Branches and cycles are allowed. A shortest-path search on pairs of event position and machine state gives zero cost to a match. Inserting a missing activity moves the machine, removing a recorded activity advances the log. All edits have positive cost. Pocket replays the proposed path and checks that the original events were each consumed exactly once, in order. Several optimal explanations may exist. A discovered model accepts the training paths exactly. Use independent cases or an explicit model to test generalization.

Case history is ordered by start time, then original zero-based data row. Ties and identical events are recorded, with no deduplication or inference of causality. Intervals are half open. Supply whole seconds on one clock or whole-second ISO timestamps with `Z` or a numeric offset. Omit the optional resource mapping for unassigned events. Labels and clocks must be consistent. Idle time is a gap in the records. It need not represent a human delay. Overlap alone cannot establish a capacity violation. Avoid sensitive case data in shared downloads.

The ten-step workflow checks case totals, waiting time, the area under the open-case curve and agreement between conformance and alignment. The eight-step workflow omits the explicit model. Malformed inputs and failed checks withhold results. Browser execution accepts only local lab operations, with up to 16 steps, a 500 KB workflow, 4 MB per result and 8 MB total. The browser checks elapsed time between synchronous operations. It cannot preempt an operation mid-call. The Node worker has a separate 15-second timeout. The log accepts up to 1,000 events, 256 cases and 128 events per case. Atlas limits CSV files to 120 KB. See each contract for further limits.

## Reproduce the evidence

```sh
python3 -IBS scripts/freeze_labs.py --check
node --disable-proto=throw --disallow-code-generation-from-strings tests/lab_process.mjs
python3 -IBS tests/test_labs.py
python3 -IBS tests/check_orbit.py --quick
python3 -IB tests/check_device.py
```

The Python runtime uses a trusted Node installation for these calculations. Atlas embeds the same first-party sources and can run without Node. No new packages are needed. The optional browser check uses an existing Chromium and Playwright installation. No physical phone was tested. Compare [independent oracles](receipts/t318-process.json), [browser parity and exports](receipts/t318-device.json) and [optional archive reconciliation](receipts/t318-portable.json).

The 18 distinct calculations are counted once across browser, CLI and MCP. The two templates add zero operations. At this checkpoint the local Orbit inventory rises from 264 to 282 IDs, including one study. The byte-pinned W08 runtime contributes 1,089 additional names after removing four overlapping IDs, giving 1,371 registered IDs including that study. Its 293 public-read records are excluded. The admission test checks every W08 example structurally and executes one cross-pack example. This is separate from activation or proof of execution for the full shared registry.
