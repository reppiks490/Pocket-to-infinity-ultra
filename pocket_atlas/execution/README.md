# Atlas portable execution bridge

This folder is an executable, name-addressed adapter for the supplied Pocket to Infinity v0.20.0/v23 full source archive. It is pinned to source commit `8d064d5afcaebd62bd6d395255eb833e6377b2ba`. It starts from the included `vendor/source-v0.20.0.zip` and independently checks the outer archive SHA-256 and nested `SOURCE_FULL.zip` SHA-256 before safely extracting the reviewed runtime to a temporary directory.

## Run a route by name

Requires Python 3.10 or newer. The runtime uses only Python's standard library; no pip install, shell execution, paid service, account token, or credential is needed for local routes.

```sh
python3 -I -B adapter.py math.summary --args '{"values":[4,7,9]}' --persist ./run-evidence
python3 -I -B adapter.py data.csv_parse --args '{"text":"team,score\\nA,8\\nB,10\\n"}'
python3 -I -B adapter.py --list --query csv
```

The included `mcp.json` exposes direct name invocation to an MCP host through `atlas_execute`, exact route search, natural-language intent recommendations, workflow preflight, custom workflow composition and four named example workflows. Intent discovery can return NEEDS_INPUT or NO_MATCH; it never executes a route by itself. `atlas_validate_workflow` checks the complete plan without executing it. `atlas_compose_workflow` runs a data-only workflow of up to 24 exact bound route names with forward-reference, input, route-kind and permission checks before the first invocation. No shell or user-supplied code is evaluated. The MCP server has a fixed allowlist for five bounded, no-key public metadata reads (GitHub repository, commit and pull request metadata; Hugging Face model and dataset metadata). These do not fetch raw datasets or run inference. No credentials are used. The MCP smoke receipt includes an actual local invocation and a live read verifying the pinned LangGraph commit; it stores only a digest and a minimal public projection of the connected response.

Calls are dispatched by exact route name. The adapter refuses unknown routes and every `public_read` route unless a separately authorized connector is added. It never evaluates input as source code. A successful local call returns a receipt with route, input and result SHA-256, runtime pin, duration, and `verified_portable` status. `--persist` writes the JSON result and a hash-linked receipt ledger. The ledger is evidence of this local run, not a signature or trusted timestamp.

The reviewed v23 runtime contains 549 bound route names: 341 local computation / bundled registry routes and 208 public-read routes. The public reads are not reported as executed by this adapter. The 150 GitHub REA cards remain `setup_required` until that exact upstream project has independent build and run evidence; README setup text and Codespaces links do not grant execution.

## Run integrated workflows and tests

```sh
python3 -I -B run_examples.py
python3 -I -B -m unittest discover -s tests -v
python3 -I -B verify_receipts.py receipts
```

Each example run creates a fresh evidence directory. Use `--output PATH` to name a new directory, or `--offline` to exercise the local routes and MCP smoke without the GitHub lookup. The bundled `receipts/` directory preserves the original run. Pass a separately retained `--expected-head` to the verifier to detect ledger truncation. Receipt chains are scoped to their output directory, and a pre-existing ledger must validate before the runtime appends to it.

For durable workflow recovery, set `POCKET_ATLAS_STATE_DIR` to a private writable directory in the MCP host environment. Calls can then pass a stable `run_id`; completed duplicate requests replay their saved result, and interrupted workflows resume from the last atomically checkpointed successful step. A run ID without a state directory returns `SETUP_REQUIRED`. An interruption between a route response and its workflow checkpoint can repeat that step when resumed. The workflow route policy permits only local computations and the reviewed no-key public reads, so this recovery path cannot repeat a production write or paid operation. The saved workflow file contains its inputs' derived outputs and receipts, so choose a private state directory when handling private input data.

The checked workflows cover CSV parse/filter/render, time-series transform/summary/bootstrap interval, dependency graph ordering, and a pinned GitHub commit lookup chained into a local SHA-256 fingerprint. `receipts/` contains synthetic inputs and outputs plus minimal public metadata projections. The checked source archive and both pins are included under `vendor/`.

## Compatibility and limits

The source ZIP identifies itself as Pocket v23 and reports 549 registered routes: 341 local-compute routes and 208 public-read routes. This is the archive currently present in this workspace. The separately described combined 720-route ZIP was not available to the session, so this handoff does not claim its revision, contents or route count. The two new workflow MCP methods are orchestration interfaces, not additional route names. The ten-domain GitHub portfolio is an audit set; its repositories have distinct licenses, dependency stacks, accelerator needs, and operational permissions. This package does not blindly install them. Route names exposed by the included Pocket runtime execute as soon as the adapter is launched, without per-route setup for local computations.

## Attribution and licenses

The Pocket baseline retains its original source commit. The packaged copy removes Site and storage identifiers from the hosting config and hosted evidence. The upstream artifact check reads the expected Site ID from `POCKET_SITE_PROJECT_ID` when validating a deployment. `SOURCE_PIN.json` records the exact changes and checksums of the supplied archive, earlier Atlas bundle, and current bundle. The original Atlas receipts reference the earlier bundle and retain their original hashes. The supplied Pocket archive includes no LICENSE or NOTICE file. The Atlas site retains its original artwork, font, Three.js and NASA credits. The repository audits reference upstream source by pinned URL.
