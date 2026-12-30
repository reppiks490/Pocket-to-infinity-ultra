# Pocket to Infinity ULTRA

A portable research toolkit, local MCP server and read-only client for the Pocket registry. Read [HANDOFF.md](HANDOFF.md) before running an activation or importing data.

## Start with the integrated catalog

Run from a trusted checkout with Python 3.11+ and Node 22+ on PATH. The decision and evidence packs require only Python. Interactive Atlas works locally in a browser. Its saved JSON runs through the CLI or an authorized MCP host. Review the generated plan before execution.

```sh
python3 -IBS pocket.py pilot counts
python3 -IBS pocket.py pilot find "select independent evidence under a character budget"
python3 -IBS pocket.py pilot describe decision.regret
python3 -IBS pocket.py pilot recipes
python3 -IBS pocket.py pilot atlas > Pocket-Atlas.html
python3 -IBS pocket.py pilot plan - < examples/orbit-evidence.json
python3 -IBS pocket.py pilot run - --approve REVIEWED_SHA256 < examples/orbit-evidence.json
```

For stdio, use `python3 -IBS /absolute/path/to/pocket.py pilot serve`. See [T-012](reports/ORBIT.md) for dependencies, verifications, deduplicated IDs, limits and wiring. Use [the snapshot checker](reports/ORBIT-PARTS.md) to audit local chunks without executing anything.

## Guided calculations for small hosts

The [guide](reports/ORBIT-GUIDE.md) can select a local calculation from
a task description and named input fields, identify missing data, prepare
a reviewable plan and return one verified field from a larger result.
Use the same JSON file on both calls. Replace the placeholder with the
`review_sha256` from the first call only after inspecting the proposal.

For [supported plain questions](reports/ORBIT-QUESTIONS.md) the client can
extract arguments and choose the output field from the question alone.

```sh
python3 -IBS pocket.py pilot question
printf '%s\n' 'What is the median of [7, 5, 8, 19]?' | python3 -IBS scripts/cpu_assist.py --text
```

For a structured request, use the JSON example.

```sh
python3 -IBS scripts/cpu_assist.py < examples/orbit-checked-choice.json
python3 -IBS scripts/cpu_assist.py --approve REVIEWED_DIGEST < examples/orbit-checked-choice.json
```

This path requires no model. The [optional CPU host](reports/ORBIT-CPU.md)
adds a local text response and reports disagreements separately. Inspect the
paired comparisons with `python3 -IBS scripts/orbit_benchmark_report.py > Pocket-Trials.html`.

## Local image studio

The current Atlas also composes bounded PNG transforms. Generate a fresh page, tap **Build contact sheet flow** or **Build resize audit flow**, then choose local PNG files in step 1. Atlas embeds those bytes into the JSON you review and save. It does not upload images or run tools in the browser. Pocket executes the approved local flow; a result JSON can be imported back into Atlas to verify each PNG's supplied SHA-256 and download the artifact. Pillow is optional and the six image routes are marked unavailable when the isolated worker runtime cannot import it. See [the T-013 handoff](reports/ORBIT-IMAGE.md) and [image worker bounds](portable_image/README.md).

Pocket also includes six typed local table transforms for condition filtering, stable multi-key sorting, arithmetic columns, grouped running totals, rolling summaries and key-quality checks. They compose with explicit data flow in a six-step recipe; the synthetic example exercises nulls and zero-division behavior without external services.

```sh
python3 -IBS pocket.py pilot recipes
python3 -IBS pocket.py pilot plan - < examples/orbit-transform.json
```

The mobile Atlas can also turn a bounded local CSV into the same six-step review flow. It starts each column as text, leaves numeric/Boolean conversion to the user, keeps filenames out of the workflow, and does not upload or run calculations in the browser. See [the CSV studio](reports/ORBIT-TABLE-STUDIO.md).

Pocket also provides seven standard-library text and exact-integer utilities
and six bounded abstract graph operations. The `text_inspection` workflow
reports reading estimates, ARI readability, literal Unicode inventory and
explicit token casing. `diagram_audit` validates a simple undirected graph,
round-trips its adjacency matrix, and reports degrees, components and cycle
structure. These are deterministic local computations with explicit bounds
and refusal cases; they do not claim to understand prose or identify real
systems. See [the utility and diagram contracts](reports/ORBIT-UTILITIES-DIAGRAMS.md).

```sh
python3 -IBS pocket.py pilot plan - < examples/orbit-text-inspection.json
python3 -IBS pocket.py pilot plan - < examples/orbit-diagram-audit.json
```

An optional independent MCP provides four bounded, read-only educational
metadata calls to the Nobel Prize and Metropolitan Museum public APIs. It is a
network connector with explicit provider attribution, no credentials, no
images, and no automatic retries; it does not change the offline route counts.
Start it only when the host permits outbound HTTPS:

```sh
python3 -IB portable_public_metadata/native_public_metadata.py list
python3 -IB portable_public_metadata/native_public_metadata.py mcp
python3 -IB portable_public_metadata/verify_metadata.py
```

See [provider limits and live receipts](reports/ORBIT-PUBLIC-METADATA.md).

```sh
python3 -IBS pocket.py pilot atlas > Pocket-Atlas.html
python3 -IBS pocket.py pilot plan - < examples/orbit-image.json
```

## Try a clean checkout

Python 3.11 or newer is sufficient for the nine built-in research operations and one composed workflow. No keys, database, installation, network or model subscription is required.

```sh
python3 -IB pocket.py counts
python3 -IB pocket.py routes "delayed feedback"
python3 -IB pocket.py get study.forecast_review
python3 -IB pocket.py execute research.event_overlap '{"start":[0,1,4],"end":[2,3,5]}'
python3 -IB pocket.py execute study.forecast_review - --plan < examples/forecast-review.json
python3 -IB pocket.py execute study.forecast_review - < examples/forecast-review.json
```

The example compares competing forecasts against first releases and revised data. Read the [methods and limitations](reports/LOCAL-RESEARCH.md) before using its results. Configure a local MCP client to run an absolute Python path with arguments `-I`, `-B`, the absolute path to `pocket.py`, and `serve`. Use `pocket_discover` then `pocket_research`. This interface has no activation, trading, credential, file or provider tool.

## Combined offline tools

Place a trusted Node.js 22+ on PATH for the [83 offline calculations](reports/ULTRA-OFFLINE.md). No npm packages are needed. The common `serve` server discovers both sets. The specialized `mcp` server supports the offline batch and workflow tools.

```sh
python3 -IB pocket.py doctor
python3 -IB pocket.py suggest "compare forecast accuracy using RMSE"
python3 -IB pocket.py get ultra.validation.point
python3 -IB pocket.py invoke ultra.validation.point --run --args '{"actual":[10,12],"predicted":[9,13]}'
python3 -IB pocket.py workflow - < examples/compare.json
python3 -IB pocket.py workflow - --run < examples/compare.json
```

Expect MAE and RMSE of 1 and mean error of 0 for this point forecast. Run `bash tests/verify.sh` for the full Linux checks, then `python3 -IBS tests/check_combined.py` for MCP discovery, planning, execution and replay. Compare with [the combined results](reports/receipts/combined.json). To check a verified copy of the registry, use `python3 -IB pocket.py queue --body DIR`. The [static audit](reports/SKILL-AUDIT.md) and [inventory comparison](reports/SKILL-REVIEW.md) never authorize activation.

## Optional components

- [Queue](reports/QUEUE.md) reconciles the project reports without contacting providers or approving downloads.
- [Skill review](reports/SKILL-REVIEW.md) compares untrusted local bundles without following instructions or running hooks.
- [Archive verification](reports/RESTORE.md) checks locally supplied parts before restoring to an unused directory. The bulk archive and Muse registry are separate from this source checkout. No release assets were visible during integration.
- [Invocation](reports/INVOKE-GUARDS.md) requires a reviewed local registry and activated package. The Linux runner requires Bubblewrap and libseccomp. U2 passes are historical receipts only on this host.
- [W08 portable bridge](reports/LOCAL-RESEARCH.md) accepts a single known package fingerprint. Local calculations are executable. Public reads are plan-only through this bridge.
- [Verification report](reports/ULTRA-INTEGRATION.md) covers reproducible tests, measurements, known limits and the branch reconciliation.

Run `python3 -I -B -S -m unittest discover -s tests -v` for the local suite. The full Linux checks require a namespace-capable host with Bubblewrap, libseccomp and zstd. No test needs a real account.
