# Pocket to Infinity · Galaxy 0.22.0

Open Pocket-Galaxy.html for the interactive galaxy and local computation without installing anything. Use the Executable tab, select Local computations, then open a tool and edit its JSON example. The images illustrate capabilities. They are independent of the results.

For the registered portable routes, extract this entire folder and start Launch.cmd on Windows or Launch.command on macOS. On Linux or if double-click launch is unavailable, run `python3 -I -B Launch.py` from this directory. The desktop app uses Python 3.10 or newer with no additional packages. It opens a local browser window. Close the launcher to stop the server. Public reads require internet access and availability of the original services. Only submit public data to them.

For an MCP host, import the plugin folder where supported. Otherwise start `python3 -I -B MCPLaunch.py` with this directory as the working directory. The supplied MCP manifest uses the same fixed isolated launcher, ignoring ambient PYTHONPATH and user-site startup imports. Use pocket_execution_routes and pocket_execute. With the original Site installed, use pocket_to_infinity for discovery and pocket_execution for approved operations. The hosted execution tool requires authenticated owner access.

ROUTE-INVENTORY.json is a generated, machine-readable list of the exact bound portable routes, with descriptions, example arguments and available input schemas. You can search this file offline or share it with a model to prepare a plan. A null schema means the runtime has additional validation rather than a complete exported schema; do not guess missing arguments. Use pocket_execute in plan mode before execution. The index is included in SHA256SUMS.txt and does not grant hosted access, prove a provider is available, or execute anything itself.

The catalog has 8,326 records, including repeated references between inventories and 654 directory leads. The online companion ZIP carries a compact public index. The full private archive preserves the original supporting material. Host actions need the corresponding connected tools. Model weights, subscriptions and credentials are separate.

Press / to search and F for full screen. Use the arrow keys in the library and Enter to open the selected star. Press Escape to close the detail panel. Save stars on this device. Motion respects system preferences.

Original Site and machine-readable guide

https://pocket-to-infinity.orange-cake-1541.chatgpt.site/

https://pocket-to-infinity.orange-cake-1541.chatgpt.site/.well-known/ai-catalog.json

Provider documentation is in source/SOURCE_PROVENANCE.md. Check the current source license before redistributing third-party components. SHA256SUMS.txt covers the enclosed files.

For headless or manual browser startup, use `python3 -I -B Launch.py --no-browser` and open the printed loopback address yourself. Launchers do not intentionally write bytecode inside the verified extraction.

For a large ZIP requiring small-file transfer, Transfer.py splits exact ZIP bytes into individually hashed 4 MiB-or-smaller pieces, checks incomplete transfers without writing any archive, and reconstructs a verified copy. See PORTABILITY.md. Use owner-provided material and the independent archive SHA; it does not upload, install or open the ZIP.
## Star Atlas and local discovery

[Star Atlas](https://pocket-to-infinity.orange-cake-1541.chatgpt.site/atlas) uses the same 8,326 discovery records and 720 execution routes. The 484 local calculations work offline. Atlas also supports 73 browser lookups from the 236 public routes. Use the desktop launcher or a connected MCP host for the others. Actual network results depend on the provider. Never treat an example or a previous result as current data.

Download [Pocket-Atlas.html](https://pocket-to-infinity.orange-cake-1541.chatgpt.site/atlas.html) to use Studio and Missions offline. In Studio, open **Find a regime change** to combine spike removal with change point detection. Choose Profile CSV for streaming statistics on every row. Import reads the whole table when you want row-level editing. Memory, tool-specific input checks, service quotas and platform limits still apply. Use the exported project JSON to transfer saved work. Star Atlas preserves its own original v2 record numbers. Use the route name for cross-app references.

The public desktop ZIP is self-contained. Its Python reader uses the public index embedded in Pocket-Galaxy.html, so keep the file beside the launcher.

Direct Python SDK imports from the extracted portable source/execution-bridge layout automatically use the packaged offline registry for pocket.overview, pocket.search and pocket.get. A missing or malformed bundled catalog refuses those three operations without contacting the public Site; other local operations remain usable. The explicit --bundled-catalog argument can select a reviewed alternate catalog. Development checkouts outside the packaged layout retain their documented public Pocket routes.

## Task-oriented local execution
The new pocket_task MCP tool plans an ordinary supported task before execution. Inspect missing inputs, permissions and route selection. Existing route count remains unchanged; host approval does not transfer. The local CLI is python -I -B source/execution-bridge/task_cli.py --goal "Build a task tracker" (plan) and --execute --emit html (explicit local execution only). Public-read tasks require exact reviewed_workflow_sha256 from the unchanged same-runtime plan and explicitly approved routes covering all steps; local CLI cannot make public calls.
