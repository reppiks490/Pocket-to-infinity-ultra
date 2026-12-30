# Pocket to Infinity · Galaxy 0.22.0

Open Pocket-Galaxy.html for the interactive galaxy and local computation without installing anything. Use the Executable tab, select Local computations, then open a tool and edit its JSON example. The images illustrate capabilities. They are independent of the results.

This v0.22.0 baseline has 720 registered routes: 484 local computations that run offline and 236 fixed-origin public reads that need internet access and provider availability. Extract this entire folder and start Launch.cmd on Windows or Launch.command on macOS. On Linux or if double-click launch is unavailable, run `python3 -I -B Launch.py` from this directory. The desktop app uses Python 3.10 or newer with no additional packages. It opens a local browser window. Close the launcher to stop the server. Only submit public data to public reads.

For an MCP host, import the plugin folder where supported. Otherwise start `python3 -I -B execution-bridge/mcp_stdio.py --bundled-catalog remote-registry.json.gz` from this directory. Use `pocket_execution_routes` to find route names and `pocket_execute` to invoke one. With the original Site installed, use `pocket_to_infinity` for discovery and `pocket_execution` for approved operations. The hosted execution tool requires authenticated owner access.

## Invoke a capability by name

Route names are the stable invocation IDs. With `pocket_execute`, run a local route directly by passing its name and JSON arguments:

```json
{"route":"math.summary","arguments":{"values":[2,4,6]},"mode":"execute"}
```

Use `pocket_execution_routes` or the offline `ROUTE-INVENTORY.json` to find names and schemas. For an ordinary-language goal, call `pocket_task` in plan mode, inspect its proposed routes and missing inputs, then execute only after authorization. Public reads remain separate, explicit operations and are not dispatched by a plan.

Task-generated tracker apps offer separate downloads for all rows and the current filtered view. Browser storage is off by default; a tracker can save edits on that device only after the user opts in, and it can clear or reset those saved edits at any time.

The catalog has 8,326 records, including repeated references between inventories and 654 directory leads. The online companion ZIP carries a compact public index. The full private archive preserves the original supporting material. Host actions need the corresponding connected tools. Model weights, subscriptions and credentials are separate.

Press / to search and F for full screen. Use the arrow keys in the library and Enter to open the selected star. Press Escape to close the detail panel. Save stars on this device. Motion respects system preferences.

Original Site and machine-readable guide

https://pocket-to-infinity.orange-cake-1541.chatgpt.site/

https://pocket-to-infinity.orange-cake-1541.chatgpt.site/.well-known/ai-catalog.json

Provider documentation is in source/SOURCE_PROVENANCE.md. Check the current source license before redistributing third-party components. SHA256SUMS.txt covers the enclosed files.


## Rebuild

With Node 24 and Python 3.10 or later, run `bash scripts/build.sh` and `node scripts/check-galaxy.mjs`. Run `python -I -B -m unittest discover -q` inside execution-bridge. The browser suite uses Playwright with Chromium. The original v13 interface is retained at /classic. Sources for the two clients are in galaxy/ and portable/.

The build can run without a private hosting configuration. It falls back to `.openai/hosting.example.json` for offline validation; set `POCKET_HOSTING_CONFIG` to a reviewed local config when you need to validate a specific host. `bash scripts/build.sh` only builds local artifacts. It does not publish or deploy them. The exact source archive identity, route reconciliation and verified checks are recorded in [BASELINE-RECONCILIATION.md](BASELINE-RECONCILIATION.md).

## Star Atlas and local discovery

[Star Atlas](https://pocket-to-infinity.orange-cake-1541.chatgpt.site/atlas) uses the same 8,326 discovery records and 720 execution routes. The 484 local calculations work offline. Atlas also supports 73 browser lookups from the 236 public routes. Use the desktop launcher or a connected MCP host for the others. Actual network results depend on the provider. Never treat an example or a previous result as current data.

Download [Pocket-Atlas.html](https://pocket-to-infinity.orange-cake-1541.chatgpt.site/atlas.html) to use Studio and Missions offline. In Studio, open **Find a regime change** to combine spike removal with change point detection. Choose Profile CSV for streaming statistics on every row. Import reads the whole table when you want row-level editing. Memory, tool-specific input checks, service quotas and platform limits still apply. Use the exported project JSON to transfer saved work. Star Atlas preserves its own original v2 record numbers. Use the route name for cross-app references.

The public desktop ZIP is self-contained. Its Python reader uses the public index embedded in Pocket-Galaxy.html, so keep the file beside the launcher.
