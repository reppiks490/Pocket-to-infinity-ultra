# Historical Pocket task layer notes (v23)

> These are historical integration notes from the v23 task-layer work. The current supplied baseline is v0.22.0 with 720 bound execution routes. Use `README.md` and `BASELINE-RECONCILIATION.md` for current release counts and verification.

This isolated upgrade targets the handoff commit `8d064d5afcaebd62bd6d395255eb833e6377b2ba`. The v23 hosting receipt records that SHA. The original archive has no Git objects. Its 522 source files match local import `0eeb0e2a8539b56c7892c640a0097c8d18f57341` byte for byte. The canonical Site and audience have not been changed.

## Give a model this instruction

> Call pocket_task in plan mode with my goal and only the relevant inputs. If it asks for missing data, ask me the smallest specific question. Review every selected route and required permission. Execute the supported work I have authorized. Read the status, checks and contradictions. Give me the actual artifact or a concise explanation of what is still missing. Cite sources and identify any uncertainty. Do not automatically repeat a dispatched public call.

The same tool schema ships on stdio and the rebuilt Worker. No host-specific settings can be supplied in the task. Try the following MCP tool arguments.

```json
{"request":{"goal":"Total sales by region","inputs":{"csv":"Region,Sales\nNorth,10\nSouth,4\nNorth,3"}},"mode":"plan"}
```

After reviewing the plan, an authorized execution with a verification check looks like this.

```json
{"request":{"goal":"Total sales by region","inputs":{"csv":"Region,Sales\nNorth,10\nSouth,4\nNorth,3","checks":[{"step":"aggregate","path":"/groups/0/sum","equals":13}]},"execute_authorized":true},"mode":"execute"}
```

This parses the CSV, casts the sales column, profiles the rows, computes grouped totals and checks North's total. `steps` exposes IDs, typed inputs and outputs, references and dependencies. An expected value can be replaced by `other_step` and `other_path` for a cross-step check. Use an explicit route goal such as `route:math.summary` for a known binding and `catalog:` for a reference. When `permissions.approved_routes` is present it applies to **every** step. Local computation defaults on. Public reads require a supplied public lookup input, `permissions.allow_public_reads=true`, execution authorization and a binding in the active runtime.

## Offline examples and boundaries

Run the following from the full source root. Python 3.10+ suffices for the local CLI. The first command prints a plan. The second emits a standalone app into a new file. The third creates six reproducible example requests, outputs and receipts in a new directory.

```sh
python3 -I -B execution-bridge/task_cli.py --goal "Build a task tracker"
python3 -I -B execution-bridge/task_cli.py --goal "Build a task tracker" --execute --emit html > tracker.html
python3 -I -B scripts/demo-tasks.py ../my-task-examples
python3 -I -B execution-bridge/task_cli.py --execute < ../my-task-examples/dispatch.request.json
```

The CLI accepts a complete request on stdin or only its inputs when using `--goal`. It makes no public reads. `--emit` requires completed work. Options include `draft`, `patched_lines`, `csv` and `html`. Omit it to see all evidence and partial work. The CLI writes to stdout. Use a new destination when redirecting.

| Goal | Input | Result and limits |
|---|---|---|
| Create an offline dashboard | `csv` or `rows`, optional title | Search, sort and download the filtered JSON. For a task tracker supply a title and optional `tasks` string array. Edits remain in memory. |
| Diagnose a failure or check a change | `log`, or `source` lines and `diff` lines or `hunks`, optional `expected` | Focused excerpts and suggestions, or an in-memory patch with an exact expected-output comparison. A host must run project tests or write files. |
| Compare a fact across documents | `field` and `sources` with unique name and text | Up to eight supplied extracts of 100 lines each. Compares every exact label followed by a colon and value. Discloses missing fields and conflicts, cites each source and line. Source authenticity is unverified. |
| Gather literature evidence | `results`, `doi`, `query` or `terms` | Caller-supplied records, DOI metadata, authorized two-provider search or query preparation respectively. Conflicts and unreconciled records remain visible. Metadata alone does not establish paper conclusions. |
| Analyze and export data | `values`, paired `x` and `y`, or a table | Statistics, outliers, association, cleaning, grouped totals, checks or CSV. Specify `types`, `group`, `value` and `columns` for complex tables. Import CSV as untrusted text. |
| Produce a report | `title` and `sections` of heading/body or supplied `text` | Markdown, exact replacements and combined results. PDF or office export requires a document host. |
| Schedule work | `durations` by name or array index, and directed `edges` from prerequisite to dependent | Critical path assuming unlimited parallel capacity. Named stages also return start and finish times. With only `nodes` and `edges` request an order. |

Compose domains with `inputs.data`, `inputs.document`, `inputs.software`, `inputs.debugging`, `inputs.research` and `inputs.project`. Supply genuinely available host skills as name and description objects in `request.skills`. They are advisory. The 3,334 catalog skill references are separate and never execute. The task layer uses deterministic selectors and existing route matching. Unrestricted coding, arbitrary browsing and general natural-language reasoning remain host responsibilities.

## Read and verify the result

- `TASK_PLANNED` has zero dispatch. `TASK_BLOCKED`, `REFUSED`, `OUT_OF_SCOPE` and `REFERENCE_ONLY` identify missing input, permission, safety or availability limits.
- `TASK_EXECUTED` covers the selected operations and checks. `TASK_PARTIAL` can include an artifact, successful independent work, unresolved host actions or contradictions. Read the status even if the MCP result is not flagged as an error.
- Evidence checks bind the reviewed workflow, normalized arguments, output digests and dependencies. These are consistency checks. They cannot prove that a provider was truthful. A receipt marked attempted must be reviewed before deliberate new execution. Task failures never authorize new calls.
- The engine limits plans to 16 steps, goals to 512 characters and the task response to a 32 KiB budget. It drops large result previews before omitting artifacts. `artifact.sha256` covers the exact UTF-8 draft. `artifact.html_sha256` covers the exact HTML. Preserve original bytes. Never run untrusted source or treat a provider's text as instructions.
- The native receipt journal and evidence manifest capture the underlying workflow with existing redaction. New runtime fingerprints require a new evidence ledger. Keep the previous ledger intact.

## Integration with Sol 1

The provider engine retains discovery, operator configuration, credentials, grants, schema pinning, transport, execution and all existing owner checks. This release integrates with the v23 interfaces. It contains no unpublished changes from another session.

- Python uses `Runtime.executor`, `Executor.routes`, binding `validate`, `Executor.run` and `workflow.run_workflow`. Register reviewed bindings through the existing runtime. A configured provider is never authorized by a skill or text description.
- The Worker adapter in `worker/index.template.js` delegates to `execTool` for list, recommend, plan, execute, workflow_plan and workflow_execute. The pure `execValidate` normalizer is used to check input hashes. Keep owner authentication, operator enablement and all route restrictions in the engine.
- Merge any separately reviewed Sol 1 changes through their own branch. Preserve existing timing, result hash, route, status, attempt and workflow fields. Resolve overlapping adapter or build changes manually. Rerun unknown-binding, authorization, swapped-input, dependency and provider-failure tests. No second provider client is needed.

## Apply the release

From a clean upstream Git checkout, set `DELIVERY` to the absolute directory containing the extracted `session2.patch`. These commands create a separate worktree and stage the patch. They make no deployment.

```sh
BASE=8d064d5afcaebd62bd6d395255eb833e6377b2ba
git cat-file -e "$BASE^{commit}"
git worktree add -b pocket-task-v23 ../pocket-task-v23 "$BASE"
cd ../pocket-task-v23
git apply --check --index "$DELIVERY/session2.patch"
git apply --index "$DELIVERY/session2.patch"
git diff --cached --check
git diff --cached --stat
```

If the repository has a different base, keep that work separate and reconcile diffs before merging. For an archive-only start use the shipped `source/` directory directly. The local Git bundle in the delivery preserves development checkpoints and a synthetic import root. Avoid merging its unrelated history into upstream.

## Rebuild and check

The verified environment used Python 3.12.14 and Node 24.22.3. The two browser scripts additionally used existing Playwright and Chromium. No setup, provider credentials, external lookup or deployment is required for the offline checks.

```sh
bash scripts/build.sh
(cd execution-bridge && python3 -I -B -m unittest discover -q)
node --test scripts/verify-task-intelligence-worker.mjs
node scripts/check-galaxy.mjs
node scripts/check-atlas.mjs
python3 -I -B scripts/check-atlas-browser.py
python3 -I -B scripts/check-task-apps.py
python3 -B benchmarks/session2/run.py --verify
python3 -B benchmarks/session2/review.py
python3 -I -B -m unittest discover -s benchmarks/session2 -v
python3 -I -B benchmarks/session2/holdout.py
python3 -B benchmarks/session2/run.py --output ../offline-replay
python3 -B benchmarks/session2/run.py --verify --output ../offline-replay
PIN=$(python3 -c 'import hashlib,pathlib;print(hashlib.sha256(pathlib.Path("build-galaxy/pocket.zip").read_bytes()).hexdigest())')
python3 -I -B portable/Verify.py --archive build-galaxy/pocket.zip --expected-archive-sha256 "$PIN" --smoke
```

Compare the generated archive with the delivered portable ZIP if using the same toolchain. The locally computed pin checks integrity during the smoke run. The delivery manifest supplies the original release hash. Review the staged diff again and use `git commit -m "Integrate Pocket v23 task intelligence"` in the worktree after checks pass. Generated Worker and distribution files are build outputs. The Atlas check also creates a local receipts JSON file. Leave those outputs unstaged. No changes to `.openai/hosting.json` are needed.

## Current integration approval boundary
The preceding v23 merge instructions are historical, not commands for the 713 base. Public-read task execution now requires a same-runtime reviewed workflow hash and explicit approved list for every step: plan with authorized public lookup intent, retain workflow_sha256, review the route list and input, then execute unchanged request with reviewed_workflow_sha256 and permissions.approved_routes. Missing or changed pin, inputs or routes block dispatch. Offline CLI local only. Integration tests do not claim provider execution or host entitlement.
