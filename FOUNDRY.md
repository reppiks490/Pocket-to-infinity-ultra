# Pocket to Infinity · Foundry

Foundry is part of `pocket.py`. The browser, CLI and MCP server use the same local engine, saved tools and run records. There is no frontend build step.

## Run it

Extract the entire ZIP into a new folder. Use Python 3.11 or newer. On Windows double-click **Start-Pocket.cmd**. The launcher chooses a free loopback port. Keep the console open. On macOS or Linux, or to use a fixed port on Windows, run this from the extracted folder (use `python3` if needed).

```sh
python -I -B -X utf8 pocket.py foundry serve --port 8792 --open
```

Open [the local app](http://127.0.0.1:8792/) if your browser does not open automatically. Use Ctrl+C to stop. A different port can be supplied with `--port`. A separate workspace can be selected with `--db path/to/workspace.sqlite3`. Keep the server on loopback. It trusts local programs with access to the machine.

Start with **Workflows → Workshop launch → Run**. With 184 bookings there are 56 places. Change capacity from 240 to 200 and rerun. The new page offers 16 places and the caption step is reused. Set **confirmed** to false to withhold availability. Availability also stays hidden when bookings exceed capacity.

| Workflow | What to try |
| --- | --- |
| Reconciled sales dashboard | Replace the CSV and the independent expected total. The sample totals 480. A mismatch stops the run. Sort the report by amount. |
| Research and training | Review supplied passages, duplicates and potential numerical conflicts. Open the self-grading quiz. |
| Venue change and forecast | Replay bookings and changes. Inspect the available-seat difference and profit distribution for the revised venue. Estimates depend on the supplied ranges. |
| Feature budget challenge | Adjust costs, hours or prerequisites. Compare impact, economy and speed policies on the same feasible set. These are deterministic policies. |
| Production desk | Adjust tasks, resources and deadlines. Download the editable HTML tracker. |
| Trailer package | Review subtitle timing, download the mesh and open the silent storyboard. Run **studio.orbit** to adjust the shape and record a silent WebM in a supported browser. |

## Build and reuse

1. Choose a tool or workflow. Edit the example input. **Check plan** validates step order, names, references and versions. The tools validate their own inputs on execution.
2. Run it. Inspect the execution record for dependencies, versions, input and output hashes, reused results and downloadable files. Use **History** to reopen earlier inputs. The last declared step determines the primary result.
3. Start with synthetic inputs for a reusable example. **Save as a reusable tool** replays the run. Each version records inputs, pinned steps and expected output hashes. Retest versions before restoring them. Compare two tools with the same cases. Ratings can break ties in later searches.
4. Export a tool pack for another workspace. **Export includes the exact example inputs**, step arguments, descriptions and nested definitions. Review them before sharing. Imported definitions must pass local replay before activation. No account data, model weights, approval history or run database is bundled automatically.
5. Under **Review a handoff**, preview and approve a specific run, destination label, audience and cost. **Accept locally** records the approved run in a local inbox. **Test lost response** commits acceptance and recovers the receipt. Repeating acceptance retrieves the same receipt. Changing the run or review fields requires a fresh approval. This never sends messages, publishes content or spends money.

Runs, notes, cache, approvals and saved tools persist in a local SQLite file under `PocketToInfinity/foundry.sqlite3` in LOCALAPPDATA, XDG_DATA_HOME or ~/.local/share. Data is stored in plain form. Use a private workspace and keep credentials out of inputs and notes. Memory searches user-supplied text and earlier runs. It does not scan your computer.

## Optional components

- **Local AI planners** uses an already installed local Ollama model at `127.0.0.1:11434`. Choose **Check installed models**, type a goal and select **Propose a workflow**. Two planner prompts and a reviewer prompt use the same model. The local service receives the goal, relevant built-in descriptions and generated proposals. Pocket uses catalog matching and a checked sales template when reconciliation is requested. Proposals can coincide or be wrong. Replace example inputs and check the draft before running. There is no automatic download or remote fallback.
- The library exposes 15 native operations and 226 pinned Pocket gateway entries. Individual gateway operations may require Node.js 22+, an optional package or a supported operating system. Availability of a descriptor alone does not verify execution on this machine. See [the gateway guide](portable_unified/README.md). Preserve original LF bytes in pinned files.
- The broader Pocket catalog, downloaded archives and external providers are separate. The ZIP contains the local Foundry app and source, with no user database, model, Python interpreter, Node runtime or third-party package. Existing project terms apply. No new license is granted.

## Automation and tests

Run `python -I -B -X utf8 pocket.py foundry mcp` for MCP over standard input and output. The tool name is `pocket_foundry`. Use `foundry request -` for one JSON request on standard input, or `foundry catalog` for local listings. A single request looks like this.

```json
{"action":"run","tool":"business.capacity","args":{"capacity":200,"booked":184}}
```

A workflow has named inputs and up to 32 steps. A reference can point to a named input or a field of a preceding result. Cycles and missing inputs are refused.

```json
{"action":"run","inputs":{"seats":200},"steps":[
  {"id":"venue","tool":"business.capacity","args":{"capacity":{"$input":"seats"},"booked":184}},
  {"id":"check","tool":"verify.equal","args":{"actual":{"$ref":"venue.available"},"expected":16}}
]}
```

Run the first command from the extracted directory. The second requires Playwright for Python and an installed Chromium browser. Both use temporary workspace data.

```sh
python -I -B -X utf8 -m unittest discover -s tests -p "test_foundry*.py" -v
python -I -B -X utf8 tests/foundry_browser.py
```

To rebuild from the Git repository, use `python -I -B scripts/package_foundry.py HEAD ../dist`. To reproduce a specific ZIP, replace HEAD with the commit in its SOURCE.json. The manifest includes every bundled source file's SHA-256. Compare the archive with its companion .sha256 file before extraction.
