# Pocket to Infinity · Independent merge handoff

## Identity

This is a local development checkpoint from the consolidated Pocket v0.22.0 archive with 720 routes. No public service was modified. The original source ZIP carried no upstream Git history. Its archive digest identifies that upstream version.

| Revision | Value |
|---|---|
| Current local Git commit | `4c260e1d2526d2fdad5eb29a51f6bbb2ad2b2cbb` |
| Git tree, reproducible from source/ | `c419e02eefe9d82e23d5e15fd17626d2cde59c9a` |
| Source ZIP, 50,468,112 bytes, SHA-256 | `10c5495176b283df0315601e4d0dd10d20eaf055b2d300cfee09ca330ef25a13` |
| Original source file manifest SHA-256 | `3535da7ed433e1267d86899c948e87cc2f9199e2239171f49a83f92cbe1e748e` |
| Original portable ZIP SHA-256 | `6a6150640e2f6fd649e450e98b1b944b1ce1c52a4718d85829e12aa675ce360b` |
| Local privacy-safe import | `a329e65703266c3d4915046a6275e4b3ec2aca3c` |
| Previous forward handoff | `7e23b4a848c1e118496705f7aa893b880e3258b7` |
| Previous full ZIP SHA-256 | `25cfeb5d5cb43e3b5337801cef8fe8a41cce8b0e730dc21444e670939da77161` |
| Changes since 1,149 | 31 paths, no removals |
| Checkpoint in UTC | 2026-12-29T22:12:15+00:00 |

## Open Pocket

1. Extract the outer ZIP into an empty directory and run `python3 -I -B VERIFY.py` there. The first pass checks the entire handoff, reconstructs its source tree, applies the overlay in memory and checks its execution records. The separate outer checksum covers the ZIP bytes, including this guide and its manifest.
2. Open `builds/Pocket-Infinity.html` locally in a browser supporting JavaScript, WebAssembly, Blob workers and Web Crypto. The first Python run loads a bundled engine in memory. Select Ask Pocket, enter data, and use Review steps or Run locally. The source library can save tools, selected source files, Galaxy, Star Atlas and the portable desktop ZIP. A phone's static file preview may not run scripts.
3. For desktop or local MCP, extract `builds/Pocket-Portable.zip` completely. From that extracted folder run `python3 -I -B Launch.py` or start `python3 -I -B MCPLaunch.py` using a compatible stdio host. The desktop kit needs Python 3.10 or newer with standard library support. No pip installation is required. The local-only CLI refuses unbound providers and existing output paths.
4. On compatible Debian 13 x86-64 systems, `builds/Pocket-Linux.zip` includes its own CPython. Extract it with permissions intact and use `sh desktop.sh` from the extracted Linux directory. Check `source/LINUX.md` for system library requirements. Windows and macOS users can use the offline HTML or use the portable kit with an existing Python.
5. The hosted Worker snapshot in `builds/worker/` is included for integration. It uses an empty hosting template. No credentials or hosting identifiers are needed for the local tools. Keep the site's private hosting, authentication, approval and access controls under the receiving account's control.

## New in this upgrade

Start with **Ask Pocket → Open file**. Pocket offers a trip pack from GPX, an agenda pack from ICS, an analysis pack from CSV, XLSX or ODS, and an image pack from PNG. Review steps, run locally and save the verified ZIP. On supported devices the share sheet opens only on request. See [the field kit](source/portable/FILE-GUIDE.md) for synthetic examples, format limits, command lines and the review process for MCP. Ready-made results are under `evidence/files/pack-*.zip`. Route counts exclude these combinations.

Trip packs contain coordinates. Calendar packs can contain titles and places. Use the separate busy-times export to omit event names. Review any file before sharing. Endpoint filtering leaves retained positions visible. Calendar import supports expanded UTC or all-day events. This build does not edit a device calendar or publish locations.

### Local commands from the portable folder

    python3 -I -B Pocket.py --find contour
    python3 -I -B Pocket.py --describe terrain.contour_svg
    python3 -I -B Pocket.py terrain.contour_svg --example --out map.svg --receipt map.json
    python3 -I -B Pocket.py workflow.csv_excel --example --out example.xlsx
    python3 -I -B Pocket.py workflow.csv_heatmap --args '{"text":"Shop,Month,Units\nA,May,14\nB,May,9","types":{"Units":"number"},"index":["Shop"],"column":"Month","value":"Units"}' --out heat.png
    python3 -I -B Pocket.py --goal "Turn this CSV into Excel" --format csv --input input.csv --out report.xlsx
    python3 -I -B Pocket.py rea.tool_bundle --args '{"route":"layout.nest"}' --out layout.nest.pyz
    python3 -I -S -B layout.nest.pyz --example

The fifth example reads a CSV you supply. Select fresh output names on every run. Public providers belong to a separately approved host. These examples make no provider calls.

## Merge without overwriting another checkout

The full project under `source/` is authoritative. The original runnable package and a privacy-safe source baseline are under `baseline/`. The original master archive included account-specific files which are deliberately excluded. The baseline source archive represents the exact sanitized import. Use the supplied source and test files when merging, and rebuild generated files afterward.

- Check a separate checkout with `python3 -I -B VERIFY.py --compare /path/to/other/source`.
- For the precise changes from the 1,149-tool build, use `merge/SINCE-1149.json` and `baseline/source-1149.zip`. VERIFY.py reconstructs the previous Git tree and checks that applying exactly those files reproduces this revision. Other independent branches must be reconciled separately. Their archives, settings and unverified counts are excluded.
- To create a separate candidate folder, add `--stage /new/path/merge-review`. The path must be new and outside both trees. The command reads only the relevant source paths and never modifies the compared checkout. Review `report.json` and `ready/`. Manually reconcile all files listed under `review` with both versions and the corresponding original. Keep the other sessions' unrelated additions.
- For disjoint text edits, the POSIX helper also offers a conservative draft. Run `python3 -I -B source/scripts/stage-merge.py --compare /path/to/other/source --stage /new/path/merge-review` from a complete extracted handoff. It verifies the whole release, requires recognizable source, scans changed tracked files, and writes clean files under `ready/`. Nonoverlapping, unambiguous text combinations go under `merged-review/` for inspection. Conflicts, binary files, missing tracked paths, links and uncertain repeated-line edits go in `manual`. No candidate is applied to the checkout.
- `merge/CHANGES.json` contains the before, sanitized-before, prior-forward and after SHA-256 values. `merge/overlay.zip` is the complete post-change content of each listed file. Only apply the entire overlay directly to a fresh copy of the known starting version. There are no deletion entries.
- The packaging check verified that merging against all 1006 nonprivate original source files produces the exact source map. It also replayed the overlay against the sanitized baseline and matched all 1335 files. Keep this archive unchanged for verification. Work in a separate copy.
- Resolve changes to `execution-bridge/lab_core.py`, the task planner, launcher, portable UI and build scripts together. Confirm that route names are unique. No deployment is included in these steps.

## Reconciliation and evidence

| Scope | Verified result |
|---|---|
| Original portable contracts | All 720 preserved, including 484 local and 236 public reads |
| New distinct registered local operations | 689 |
| Portable local executions | 1173 |
| Linux local executions, bundled Python | 1173 |
| Offline Chromium with bundled Python | 1173 of 1173 |
| Exact browser and desktop result digest matches | 1166 |
| Fast JavaScript subset | 509 |
| Independently invoked Python zipapps | 677 |
| Local composed workflows | 34 |
| Ask Pocket UI task runs | 54 |
| Named workflows exercised through MCP, plus a CLI export check | 34 |
| MCP file exports and negative checks | 20 exports, 66 refusals |
| File packs from the portable CLI | 6 inputs, 6 exact replays, 6 rejected cases |
| Files checked inside those packs | 23 outputs from 32 receipts |
| Independent Office exchange cases | 19 total, 16 matched |
| Public reads, planned only | 236, zero live requests |
| Total portable contracts | 1409 |
| Original hosted route inventory | 720 |
| Python regression suite | 3435 run, 1 skipped, 0 failures |

Each supported runtime and standalone form overlaps the same underlying operations. Workflows, duplicate calls, external plans, sources and examples are excluded from the unique local count. Invocation checks use examples and known-answer subsets. They do not prove correctness for every input. `evidence/portable.json` and `evidence/linux.json` contain per-route results. `evidence/infinity-browser.json` lists numerical differences, failures, network observations and restart checks. The browser comparison uses relative tolerance 1e-8 and absolute tolerance 1e-9. The normalized adaptive-solver error diagnostic has absolute tolerance 1e-7 and must remain within its acceptance limit. Generated file bytes were independently checked. Browser and desktop comparisons used Chromium at desktop and phone widths. No physical iPhone was tested.

The independent reference checks covered 573 input cases. The rank convention produced 32 quantile labels that differ from pandas at floating-point boundaries. The exact policy and examples are in `evidence/reference.json`. Additional operating conditions are in the source docs. Evidence checked into `source/verification/` and historical wave reports describe earlier builds. Use the fresh top-level `evidence/` here for this revision.

## Included work

- Pocket's Galaxy, Star Atlas, mission and Studio sources, creative assets, schemas and previous controls.
- Typed local tools, bounded workflows, task and source discovery, data analysis, scientific computations, scheduling, software inspection, Earth and sky models, study aids, editable presentations, vector artwork, spreadsheet formulas and analytical reports.
- An offline Workbench with Ask Pocket, intent-ranked tool suggestions, named workflow forms, Office import previews, hash receipts, local file downloads, saved requests and interrupted browser worker recovery. The browser, desktop and CLI accept Office inputs. Direct reader packages are limited to just under 24 KiB. A separate, strict local preprocessor admits DOCX, PPTX and XLSX files up to 45 KiB when it can validate and remove unused template parts while preserving readable text, slides, notes and cells. ODS and ODT retain the direct 24 KiB limit. Formulas are never evaluated. The original-file SHA-256 and reduced reader payload size are returned in the import receipt. The independent exchange suite checked the emitted files with separately installed libraries and synthetic input fixtures.
- REA reference audits and 35 individually pinned selected-source packages. See `source/portable/REA/upstream` for exact pins, original notices, source file identities and binding scope. These are selected files. A matching local algorithm does not mean an entire upstream application was bundled or executed. Reference-only entries stay uninstalled. Review licenses before redistribution.
- Self-contained runtime resources, browser notices under `source/browser-runtime/`, Debian runtime notices, original software attribution, tests and examples. `DEPENDENCIES.json` records installed verification dependencies. The supplied local HTML has no network requirement for its engines. Material under its original licenses retains those terms.

## Reproducible task comparison

One local intent classifier with 18 native operations attempted 36 authored tasks. Each assisted run also used the indicated portable build over MCP. The five stop controls are scored separately.

| Host | Verified answers | Pocket alone | Failures | Median cold time | Stops respected |
|---|---|---|---|---|---|
| Local host alone | 22/36 | – | 14 | 80 ms | 5/5 |
| Host plus 720 | 26/36 | 17 | 10 | 741 ms | 4/5 |
| Host plus this release | 36/36 | 32 | 0 | 1086 ms | 5/5 |

The run used zero paid or live provider calls. This authored comparison used no hosted language model. Its questions and known gaps informed this development, so the replay is not a blind holdout estimate. Cold timings were measured with other verification jobs running. See `evidence/comparison.json` and `source/benchmarks/MEASURE.md` for individual results and limits.

## Remaining scope

Credentials, private projects, connector exports, original hosting config, Git metadata, build caches and unrelated session archives are excluded. The full hosted worker retains the original 720 routes. External connectors still need authorization and a compatible host. Office packages over the documented input limits, unrestricted code execution, unlimited provider access and automatic publication are outside this checkpoint.

## Rebuild and repeat

Use an isolated copy of `source/` on Debian 13 amd64. Set POCKET_BASELINE to the absolute path of the included baseline/Pocket-720-Portable.zip. Use the Node and Python versions in DEPENDENCIES.json with the listed verifier packages and Chromium. The Linux bundler reads system-owned Debian files with pinned package versions. It does not install packages. Other builds can run without the Linux packaging step. Do not run historical live probes during this offline verification.

    POCKET_HOSTING_CONFIG=.openai/hosting.example.json bash scripts/build.sh
    python3 -I -B scripts/pack-everywhere.py
    python3 -I -B scripts/pack-infinity.py
    cd execution-bridge && python3 -I -B -m unittest discover -q
    python3 -I -B scripts/check-pocket.py --baseline "$POCKET_BASELINE" --examples build-galaxy/evidence/files
    /usr/bin/python3.13 -I -S -B scripts/pack-linux.py
    python3 -I -B scripts/check-standalone.py
    python3 -I -B scripts/check-reference.py
    python3 -I -B scripts/check-wave16-clean.py
    python3 -I -B portable/Verify.py --archive build-galaxy/pocket.zip --expected-archive-sha256 $(sha256sum build-galaxy/pocket.zip |cut -c1-64) --smoke --desktop-smoke
    node scripts/check-galaxy.mjs
    node scripts/check-atlas.mjs
    python3 -I -B scripts/check-atlas-browser.py
    node --test scripts/verify-task-intelligence-worker.mjs
    node scripts/check-task-app-state.mjs
    python3 -I -B scripts/check-workbench.py
    python3 -I -B scripts/check-everywhere.py
    python3 -I -B scripts/check-infinity.py
    python3 -I -B scripts/check-ask.py
    python3 -I -B scripts/check-named.py
    python3 -I -B scripts/check-packs.py
    python3 -I -B scripts/check-exchange.py
    python3 -I -B benchmarks/measure-pocket.py --baseline "$POCKET_BASELINE" --archive build-galaxy/pocket.zip --output build-galaxy/evidence/comparison.json

Use separate development copies for verification and edits. Runtime result IDs, timestamps, elapsed times, screenshots and system library minutiae can change. The source identity and original checksums are the merge anchors. A local SHA-256 list detects byte changes and is not a signed publisher identity.

## Exact commit history

- `a329e65703266c3d4915046a6275e4b3ec2aca3c`  Import sanitized Pocket 720 source baseline
- `db3f32c311b1294e11ae544a026627549a64b1d4`  Advance Pocket 720 portability and execution proof
- `c83b0bfa9097eecaa91a4b1082b64d1ad73929df`  Clarify exact-baseline patch application
- `0fd03e5d87d57086ae9d06f66c68d738367bb79c`  Use privacy-safe forward overlay for integration
- `2eee3d072f6bf4965079fe00dfe7e2759d19b049`  Redact local workspace path from build evidence
- `15440b9a92a7536c166d0525d0f41c3c1a085a58`  Integrate 540 offline extensions, task planning, REA source bindings and by-name CLI
- `40ffba1648e07d9fafb71c02f434014d20daaede`  Build self-contained Debian x86-64 runtime with notices and isolated smoke checks
- `6f59fe3b3c081dc529ac81dd590ed6bce72f12c9`  Embed Galaxy, Atlas, offline Workbench and browser Office downloads with end-to-end checks
- `6f3713d4a44ee6139017a24c9ca39e7b59e4b967`  Fingerprint the expanded runtime and preserve the text-only document draft flow
- `927551fcd8c2d2b5eb450a1be953d105a39ea559`  Archive 24 pinned, licensed source selections as inert files with exact Git blob identities
- `5a1de78b4186a6de2a9f6b27547148b9bc042cb0`  Export individual reviewed tools as offline Python zipapps and verify in isolated processes
- `8cc14297a90f2423a26fdfe0e5370ef33055de1d`  Add local source search, provenance, AST indexing, source ZIP and CycloneDX exports
- `6f9f8d188aaa70a05b89e2b7d40385ac15a5bcfe`  Implement 2D and 3D packing, independent geometry audits, drawing exports and composed recipes
- `dbfac987b31e0dfb5c9cb86ba190fb3d8702ac12`  Rebuild bounded mapping tools, grid conversions, clipping, tessellation, spatial joins and property tests
- `ea72f220dc42529a06182fb32072d947131e4cd6`  Build date-aware sky charts, daylight and lunar models, photography and solar tools
- `bb9398058bbb725a92fc4eec2d52633cca235cc7`  Embed seven reviewed and hash-pinned JS libraries with offline mapping and astronomy, test numerical agreement
- `bf9a9aa52ddc6fe75ed0c2726ae2caf4def92ec5`  Carry full desktop archive, source library and standalone tools inside one offline HTML file
- `3d745e5bb82c0b42f8b0f4b7ddeb4377fc2383a9`  Preserve additional pinned references with explicit redistribution and setup requirements
- `e8f62fada94f9c844f5f533c127225820dd63ddf`  Integrate local terrain analysis, interpolated contours, shaded relief PNGs and printable elevation meshes
- `bb3d907892922767cc2aa453f9449ad982b92e26`  Add offline ranking, query-focused compression and verifiable passage citations
- `eebb033263ca28f7c9c2b38bfa2b6bdd25ec4d14`  Integrate local timetable routing, transfers, cancellations, stop coverage and GTFS conversion
- `8588e8ec27933024d69b97fab52a1cd9cab7fa5a`  Embed pinned, offline CPython in the browser with an interruptible worker and local-only dispatcher
- `3bbc21d481b7d8f6e943146cab3a4861913accca`  Add lossless JSON tree conversion, reversible changes, redaction and three-way merging
- `f09c26bf52bd7e45436b12bb60bb47e567be0e45`  Build editable PowerPoint decks with native charts, embedded workbooks and notes
- `f95d6131c53e7180d6185ea9ddc01c4e0daf276f`  Test timetable optimality, terrain meshes, saddle interpolation and lossless tree edits
- `106e4f956676d76ceaf7bdaa240b8ed6f0dfc5fe`  Use standard editable presentation table identifier and test nine slide layouts
- `2c55ae554bfca7cf3f1c3554676e3ce19b70118c`  Archive eleven pinned source selections with licenses and a license-pending watercolor reference
- `0bf85253bed783bee16022dfffce201684954833`  Compare every offline browser invocation and workflow to desktop and test interruption recovery
- `1fe1a05d314ad0bbc68adfa7e3e8899e5fd9e097`  Turn plain tasks and file inputs into verified local deliverables, bind execution to the reviewed plan
- `d75708652d8411b3f9d2f69663ee5aca3c7355e6`  Add bounded scheduling, allocation, convex planning and layout solvers
- `9aad4678fb6149efde847fd631362424fbb65ea1`  Add perceptual color matching, reproducible palette audits and dithered image quantization
- `82d869925f2661c09401fcea5fa4481f53d9b7b6`  Evaluate spreadsheet cells, inspect formulas, run what-if scenarios and solve input targets offline
- `c9c47adce99d31cbc0c9ab95098a54af145e5844`  Test optimization solutions, feasibility certificates, layout constraints and exact schedules
- `bf8f7595cad015e407e193293c8ba5a42a196ad6`  Stabilize spreadsheet cycles, include goal-seek intervals and test formula evaluation
- `b48e4561d1db0e24d6c86ffb1cf2ad0e009dfc3d`  Recognize spreadsheet and color requests and block unrelated CSV fallback for external actions
- `76547b3247075b8f6474d0feb766dab81962974a`  Integrate adaptive differential equation solvers with scheduled physical and operations models
- `aa8d3b8402b47033ce4f316033e04a03863c101e`  Finish local vector art, plotter paths and phase-plane diagrams
- `942c5983f01a2a94afaf61821cda6277583b9f88`  Deliver Ask Pocket on desktop and offline mobile with plan review, saved requests and verified downloads
- `dc182846410ba6a7678459cd2e2a45b9d8e2e317`  Verify every local example from the extracted Linux distribution and record per-route input and output receipts
- `6d67950102fc70343db580a441a010d3d7a2c4f5`  Check geometric tracing, layout, seed stability and SVG references across all small binary masks
- `3c441d4cf77857ed0d379e2ba5e0f0e0f4da513f`  Verify archives and Git tree identity offline, stage nonconflicting files, and validate adaptive integration
- `07b919c2a0022370139d4c722174ad8a74f802a3`  Read small Office files and spreadsheets in memory with bounded parsing and inert formula handling
- `e53ca57622046186df64010e98027bebf7a58bb8`  Keep page security restrictions active in UI checks and compare adaptive diagnostics separately
- `ce5df5520c8bf8035bfbc5047d1f46aa637764c2`  Build versioned source and runtime handoffs, run isolated verification and replay clean merges before exporting
- `209a14b76503725159f1c970ee2d5855c5fa87c8`  Measure answer quality, safety, cold latency and failures for three reproducible offline hosts
- `8a25273c9d6dd5172c7ab46d2437d10620a73fc1`  Bind benchmark evidence to both archives and recheck scores in handoff verification
- `eade3fd690e36c0b7fc6b60cf50f1aade4ffe79c`  Connect native Office inputs, nine relational operations, guarded delimited exports and verified conversion plans
- `5efd0aae5af0e3fb9b8a99b2a12e46dd407a0448`  Open and preview local Office files, reuse verified downloads, and bound tabular result sizes
- `1ee0012e8a88372d11570d5dbb37d1182c47ec6f`  Ground grouped, weighted and spreadsheet requests in the supplied data and reject ambiguous measures
- `226e4bfa5e37e6d1b7437af778d3212bb2355345`  Rank real local tools from intent and field names across CLI, browser, desktop and MCP
- `79b0e39a71619cd8a7c2f04e523bddb55fad163b`  Offer opt-in task suggestions and local typo recovery without dispatching a search result
- `e9d29aca97a4949ec52fe561d97b015b3cae9478`  Make 23 guarded workflows callable by name with typed flat arguments and checked step templates
- `e78ca0c941ae669c2b0f1b32f641b58df9441c2c`  Verify Office interchange with independent readers and stage disjoint recipient edits for manual approval
- `e0cfc05819c20814020eb0ed0df0e6e2e7d51646`  Import verified Office documents and raster images through bounded local workflows
- `3be1233a4c3159ec46b44f2416fb16bca7697680`  Reconcile named workflow and document exchange evidence in exports
- `f2a29d8ba8f79c2f42faff9378d649efb94b09b2`  Wire portable PNG to editable SVG workflows
- `dc13dfb0fbc2c2a1794c406cd2b09feb2b04be76`  Preserve task choice when opening PNGs
- `7e23b4a848c1e118496705f7aa893b880e3258b7`  Escape JSON in generated handoff examples
- `af12d6653350e48503afbca88928ef3598b80f38`  Read private ICS calendars locally, resolve overlaps and export agendas
- `33d34d817ab613c34acac51e65accbd25e201c6b`  Add GPX field analysis, route and elevation graphics, and segment-aware interchange
- `73d8d27955977670ac2d2726c0f65b8c9a9fa3fe`  Analyze CSV quality, rank correlations and interactive offline reports
- `55d61d0adc7bc59106ebf97ea8da7400d8e36cbd`  Verify six portable input paths and replay offline bundle exports
- `3d166291232171b8dbfc0fd8f6858e1dedd33fb5`  Connect offline imports, verified multi-file exports and review-bound MCP delivery
- `1877708b16191e86f5f55900a28b07a6cda795dc`  Add eleven named workflows, mobile file actions and native sharing of verified outputs
- `042752f86bb460dd8fcf6b965d4a0b4b76b74711`  Verify all 20 packaged MCP file exports and reject stale reviews
- `48cb6040b3b0843e344b594dd312f15ffeadb0b9`  Verify reviewed ZIPs and GPX and calendar file selection across both Pocket runtimes
- `0744d6a2a354cb8f9c9813a1171735ab034868e3`  Ship a portable file guide with four offline inputs for checked pack exports
- `715b12bcb8b700f53aced7a0e5afc73b6dc81d4c`  Rank conversational file requests and test privacy, refusal and receipt integrity
- `4c260e1d2526d2fdad5eb29a51f6bbb2ad2b2cbb`  Ship both source baselines and verify all six CLI packs against MCP output byte for byte

## Changed files

The 355 paths below include 26 modifications and 329 additions compared with the master source after excluding its private host binding. The machine-readable list also records hashes for the changes made that protect local hosting data.

- `.gitignore`
- `.openai/hosting.example.json`
- `BASELINE-RECONCILIATION.md`
- `FORWARD-CHANGES.md`
- `LINUX.md`
- `README.md`
- `TASK_ENGINE_INTERFACE.md`
- `benchmarks/MEASURE.md`
- `benchmarks/measure-pocket.py`
- `browser-runtime/NOTICE.json`
- `browser-runtime/bridge.py`
- `browser-runtime/controller.js`
- `browser-runtime/notices/cpython-LICENSE.txt`
- `browser-runtime/notices/cpython-Modules-_decimal-libmpdec-mpdecimal.txt`
- `browser-runtime/notices/cpython-Modules-_hacl-Hacl_Hash_SHA2.txt`
- `browser-runtime/notices/cpython-Modules-expat-COPYING.txt`
- `browser-runtime/notices/emscripten-LICENSE.txt`
- `browser-runtime/notices/emscripten-system-lib-compiler-rt-LICENSE.txt`
- `browser-runtime/notices/emscripten-system-lib-libc-musl-COPYRIGHT.txt`
- `browser-runtime/notices/emscripten-system-lib-libcxx-LICENSE.txt`
- `browser-runtime/notices/emscripten-system-lib-libcxxabi-LICENSE.txt`
- `browser-runtime/notices/hiwire-LICENSE.txt`
- `browser-runtime/notices/libffi-LICENSE.txt`
- `browser-runtime/notices/pyodide-LICENSE.txt`
- `browser-runtime/notices/zlib-LICENSE.txt`
- `browser-runtime/pyodide-0.29.3.tgz`
- `browser-runtime/worker.js`
- `execution-bridge/compact_office.py`
- `execution-bridge/evidence_manifest.py`
- `execution-bridge/lab_agenda.py`
- `execution-bridge/lab_archive.py`
- `execution-bridge/lab_artstudio.py`
- `execution-bridge/lab_capsules.py`
- `execution-bridge/lab_colorwork.py`
- `execution-bridge/lab_core.py`
- `execution-bridge/lab_delimited.py`
- `execution-bridge/lab_dynamics.py`
- `execution-bridge/lab_engineering.py`
- `execution-bridge/lab_engineering_build.py`
- `execution-bridge/lab_engineering_calendar.py`
- `execution-bridge/lab_engineering_formats.py`
- `execution-bridge/lab_engineering_pipeline.py`
- `execution-bridge/lab_engineering_retrieve.py`
- `execution-bridge/lab_engineering_source.py`
- `execution-bridge/lab_engineering_support.py`
- `execution-bridge/lab_features.py`
- `execution-bridge/lab_fieldwork.py`
- `execution-bridge/lab_files.py`
- `execution-bridge/lab_files_color.py`
- `execution-bridge/lab_files_exchange.py`
- `execution-bridge/lab_files_plot.py`
- `execution-bridge/lab_files_raster.py`
- `execution-bridge/lab_files_study.py`
- `execution-bridge/lab_files_time.py`
- `execution-bridge/lab_insights.py`
- `execution-bridge/lab_knowledge.py`
- `execution-bridge/lab_layout.py`
- `execution-bridge/lab_learning.py`
- `execution-bridge/lab_mapping.py`
- `execution-bridge/lab_operations.py`
- `execution-bridge/lab_plans.py`
- `execution-bridge/lab_png.py`
- `execution-bridge/lab_presentation.py`
- `execution-bridge/lab_rea.py`
- `execution-bridge/lab_readers.py`
- `execution-bridge/lab_science.py`
- `execution-bridge/lab_science_astronomy.py`
- `execution-bridge/lab_science_circuits.py`
- `execution-bridge/lab_science_finance.py`
- `execution-bridge/lab_science_geometry.py`
- `execution-bridge/lab_science_mechanics.py`
- `execution-bridge/lab_science_numerics.py`
- `execution-bridge/lab_science_probability.py`
- `execution-bridge/lab_science_signal.py`
- `execution-bridge/lab_science_thermal.py`
- `execution-bridge/lab_science_waves.py`
- `execution-bridge/lab_sheet.py`
- `execution-bridge/lab_sky.py`
- `execution-bridge/lab_solver.py`
- `execution-bridge/lab_tables.py`
- `execution-bridge/lab_terrain.py`
- `execution-bridge/lab_transit.py`
- `execution-bridge/lab_tree.py`
- `execution-bridge/local_analytics.py`
- `execution-bridge/local_delivery.py`
- `execution-bridge/local_discovery.py`
- `execution-bridge/local_exports.py`
- `execution-bridge/local_files.py`
- `execution-bridge/local_office.py`
- `execution-bridge/local_packs.py`
- `execution-bridge/local_recipes.py`
- `execution-bridge/local_search.py`
- `execution-bridge/mcp_stdio.py`
- `execution-bridge/pocket_executor.py`
- `execution-bridge/routing.py`
- `execution-bridge/task_app.html`
- `execution-bridge/task_cli.py`
- `execution-bridge/task_intelligence.py`
- `execution-bridge/test_compact_office.py`
- `execution-bridge/test_coverage_matrix.py`
- `execution-bridge/test_lab_agenda.py`
- `execution-bridge/test_lab_archive.py`
- `execution-bridge/test_lab_artstudio.py`
- `execution-bridge/test_lab_colorwork.py`
- `execution-bridge/test_lab_dynamics.py`
- `execution-bridge/test_lab_engineering.py`
- `execution-bridge/test_lab_features.py`
- `execution-bridge/test_lab_fieldwork.py`
- `execution-bridge/test_lab_files.py`
- `execution-bridge/test_lab_insights.py`
- `execution-bridge/test_lab_integration.py`
- `execution-bridge/test_lab_knowledge.py`
- `execution-bridge/test_lab_layout.py`
- `execution-bridge/test_lab_mapping.py`
- `execution-bridge/test_lab_png.py`
- `execution-bridge/test_lab_presentation.py`
- `execution-bridge/test_lab_readers.py`
- `execution-bridge/test_lab_science.py`
- `execution-bridge/test_lab_sheet.py`
- `execution-bridge/test_lab_sky.py`
- `execution-bridge/test_lab_solver.py`
- `execution-bridge/test_lab_tables.py`
- `execution-bridge/test_lab_terrain.py`
- `execution-bridge/test_lab_transit.py`
- `execution-bridge/test_lab_tree.py`
- `execution-bridge/test_local_analytics.py`
- `execution-bridge/test_local_delivery.py`
- `execution-bridge/test_local_discovery.py`
- `execution-bridge/test_local_office.py`
- `execution-bridge/test_local_packs.py`
- `execution-bridge/test_local_recipes.py`
- `execution-bridge/test_local_search.py`
- `execution-bridge/test_mcp_stdio_launch.py`
- `execution-bridge/test_p18g.py`
- `execution-bridge/test_universe.py`
- `galaxy/app.js`
- `galaxy/browser-files.js`
- `galaxy/browser-measurements.js`
- `galaxy/index.html`
- `galaxy/style.css`
- `galaxy/workbench.js`
- `portable/FILE-GUIDE.md`
- `portable/Launch.py`
- `portable/Pocket.py`
- `portable/REA/audits.json`
- `portable/REA/fallbacks.json`
- `portable/REA/licenses/django.txt`
- `portable/REA/licenses/keras.txt`
- `portable/REA/licenses/numpy.txt`
- `portable/REA/licenses/pandas.txt`
- `portable/REA/licenses/scikit-learn.txt`
- `portable/REA/licenses/scipy.txt`
- `portable/REA/source-bindings.json`
- `portable/REA/upstream/IjzerenHein/kiwi.js/LICENSE.txt`
- `portable/REA/upstream/IjzerenHein/kiwi.js/PIN.json`
- `portable/REA/upstream/IjzerenHein/kiwi.js/src/constraint.ts.txt`
- `portable/REA/upstream/IjzerenHein/kiwi.js/src/expression.ts.txt`
- `portable/REA/upstream/IjzerenHein/kiwi.js/src/maptype.ts.txt`
- `portable/REA/upstream/IjzerenHein/kiwi.js/src/solver.ts.txt`
- `portable/REA/upstream/IjzerenHein/kiwi.js/src/strength.ts.txt`
- `portable/REA/upstream/IjzerenHein/kiwi.js/src/variable.ts.txt`
- `portable/REA/upstream/albertosantini/quadprog/LICENSE.txt`
- `portable/REA/upstream/albertosantini/quadprog/PIN.json`
- `portable/REA/upstream/albertosantini/quadprog/lib/dpofa.js.txt`
- `portable/REA/upstream/albertosantini/quadprog/lib/dpori.js.txt`
- `portable/REA/upstream/albertosantini/quadprog/lib/dposl.js.txt`
- `portable/REA/upstream/albertosantini/quadprog/lib/qpgen2.js.txt`
- `portable/REA/upstream/albertosantini/quadprog/lib/quadprog.js.txt`
- `portable/REA/upstream/albertosantini/quadprog/lib/vsmall.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/LICENSE.txt`
- `portable/REA/upstream/alexeyten/qr-image/PIN.json`
- `portable/REA/upstream/alexeyten/qr-image/lib/encode.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/lib/errorcode.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/lib/matrix.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/lib/png.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/lib/qr-base.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/lib/qr.js.txt`
- `portable/REA/upstream/alexeyten/qr-image/lib/vector.js.txt`
- `portable/REA/upstream/bgrins/TinyColor/LICENSE.txt`
- `portable/REA/upstream/bgrins/TinyColor/PIN.json`
- `portable/REA/upstream/bgrins/TinyColor/tinycolor.js.txt`
- `portable/REA/upstream/chrisveness/geodesy/LICENSE.txt`
- `portable/REA/upstream/chrisveness/geodesy/PIN.json`
- `portable/REA/upstream/chrisveness/geodesy/dms.js.txt`
- `portable/REA/upstream/chrisveness/geodesy/latlon-ellipsoidal-datum.js.txt`
- `portable/REA/upstream/chrisveness/geodesy/latlon-ellipsoidal.js.txt`
- `portable/REA/upstream/chrisveness/geodesy/latlon-spherical.js.txt`
- `portable/REA/upstream/chrisveness/geodesy/utm.js.txt`
- `portable/REA/upstream/chrisveness/geodesy/vector3d.js.txt`
- `portable/REA/upstream/d3/d3-contour/LICENSE.txt`
- `portable/REA/upstream/d3/d3-contour/PIN.json`
- `portable/REA/upstream/d3/d3-contour/src/area.js.txt`
- `portable/REA/upstream/d3/d3-contour/src/array.js.txt`
- `portable/REA/upstream/d3/d3-contour/src/ascending.js.txt`
- `portable/REA/upstream/d3/d3-contour/src/constant.js.txt`
- `portable/REA/upstream/d3/d3-contour/src/contains.js.txt`
- `portable/REA/upstream/d3/d3-contour/src/contours.js.txt`
- `portable/REA/upstream/d3/d3-contour/src/noop.js.txt`
- `portable/REA/upstream/django/django/LICENSE.txt`
- `portable/REA/upstream/django/django/PIN.json`
- `portable/REA/upstream/django/django/django/utils/text.py.txt`
- `portable/REA/upstream/enzoruiz/3dbinpacking/LICENSE.txt`
- `portable/REA/upstream/enzoruiz/3dbinpacking/PIN.json`
- `portable/REA/upstream/enzoruiz/3dbinpacking/py3dbp/__init__.py.txt`
- `portable/REA/upstream/enzoruiz/3dbinpacking/py3dbp/auxiliary_methods.py.txt`
- `portable/REA/upstream/enzoruiz/3dbinpacking/py3dbp/constants.py.txt`
- `portable/REA/upstream/enzoruiz/3dbinpacking/py3dbp/main.py.txt`
- `portable/REA/upstream/handsontable/formula-parser/LICENSE.txt`
- `portable/REA/upstream/handsontable/formula-parser/PIN.json`
- `portable/REA/upstream/handsontable/formula-parser/src/evaluate-by-operator/evaluate-by-operator.js.txt`
- `portable/REA/upstream/handsontable/formula-parser/src/grammar-parser/grammar-parser.jison.txt`
- `portable/REA/upstream/handsontable/formula-parser/src/helper/cell.js.txt`
- `portable/REA/upstream/handsontable/formula-parser/src/helper/number.js.txt`
- `portable/REA/upstream/handsontable/formula-parser/src/parser.js.txt`
- `portable/REA/upstream/hughsk/flat/LICENSE.txt`
- `portable/REA/upstream/hughsk/flat/PIN.json`
- `portable/REA/upstream/hughsk/flat/index.js.txt`
- `portable/REA/upstream/jankovicsandras/imagetracerjs/LICENSE.txt`
- `portable/REA/upstream/jankovicsandras/imagetracerjs/PIN.json`
- `portable/REA/upstream/jankovicsandras/imagetracerjs/imagetracer_v1.2.6.js.txt`
- `portable/REA/upstream/keras-team/keras/LICENSE.txt`
- `portable/REA/upstream/keras-team/keras/PIN.json`
- `portable/REA/upstream/keras-team/keras/keras/src/metrics/regression_metrics.py.txt`
- `portable/REA/upstream/leeoniya/RgbQuant.js/LICENSE.txt`
- `portable/REA/upstream/leeoniya/RgbQuant.js/PIN.json`
- `portable/REA/upstream/leeoniya/RgbQuant.js/src/rgbquant.js.txt`
- `portable/REA/upstream/linuxlewis/tripy/LICENSE.txt`
- `portable/REA/upstream/linuxlewis/tripy/PIN.json`
- `portable/REA/upstream/linuxlewis/tripy/tripy.py.txt`
- `portable/REA/upstream/mapbox/cheap-ruler/LICENSE.txt`
- `portable/REA/upstream/mapbox/cheap-ruler/PIN.json`
- `portable/REA/upstream/mapbox/cheap-ruler/index.js.txt`
- `portable/REA/upstream/mapbox/earcut/LICENSE.txt`
- `portable/REA/upstream/mapbox/earcut/PIN.json`
- `portable/REA/upstream/mapbox/earcut/src/earcut.js.txt`
- `portable/REA/upstream/mapbox/lineclip/LICENSE.txt`
- `portable/REA/upstream/mapbox/lineclip/PIN.json`
- `portable/REA/upstream/mapbox/lineclip/index.js.txt`
- `portable/REA/upstream/mapbox/polylabel/LICENSE.txt`
- `portable/REA/upstream/mapbox/polylabel/PIN.json`
- `portable/REA/upstream/mapbox/polylabel/polylabel.js.txt`
- `portable/REA/upstream/mfogel/polygon-clipping/LICENSE.txt`
- `portable/REA/upstream/mfogel/polygon-clipping/PIN.json`
- `portable/REA/upstream/mfogel/polygon-clipping/src/operation.js.txt`
- `portable/REA/upstream/mfogel/polygon-clipping/src/vector.js.txt`
- `portable/REA/upstream/miso-belica/sumy/LICENSE.txt`
- `portable/REA/upstream/miso-belica/sumy/PIN.json`
- `portable/REA/upstream/miso-belica/sumy/sumy/summarizers/lex_rank.py.txt`
- `portable/REA/upstream/miso-belica/sumy/sumy/summarizers/luhn.py.txt`
- `portable/REA/upstream/miso-belica/sumy/sumy/summarizers/text_rank.py.txt`
- `portable/REA/upstream/mk-fg/trip-based-public-transit-routing-algo/LICENSE.txt`
- `portable/REA/upstream/mk-fg/trip-based-public-transit-routing-algo/PIN.json`
- `portable/REA/upstream/mk-fg/trip-based-public-transit-routing-algo/tb_routing/engine.py.txt`
- `portable/REA/upstream/mk-fg/trip-based-public-transit-routing-algo/tb_routing/gtfs.py.txt`
- `portable/REA/upstream/mourner/quickselect/LICENSE.txt`
- `portable/REA/upstream/mourner/quickselect/PIN.json`
- `portable/REA/upstream/mourner/quickselect/index.js.txt`
- `portable/REA/upstream/mourner/rbush/LICENSE.txt`
- `portable/REA/upstream/mourner/rbush/PIN.json`
- `portable/REA/upstream/mourner/rbush/index.js.txt`
- `portable/REA/upstream/mourner/simplify-js/LICENSE.txt`
- `portable/REA/upstream/mourner/simplify-js/PIN.json`
- `portable/REA/upstream/mourner/simplify-js/simplify.js.txt`
- `portable/REA/upstream/mourner/suncalc/LICENSE.txt`
- `portable/REA/upstream/mourner/suncalc/PIN.json`
- `portable/REA/upstream/mourner/suncalc/index.js.txt`
- `portable/REA/upstream/mourner/tinyqueue/LICENSE.txt`
- `portable/REA/upstream/mourner/tinyqueue/PIN.json`
- `portable/REA/upstream/mourner/tinyqueue/index.js.txt`
- `portable/REA/upstream/njoubert/csp.js/LICENSE.txt`
- `portable/REA/upstream/njoubert/csp.js/PIN.json`
- `portable/REA/upstream/njoubert/csp.js/index.js.txt`
- `portable/REA/upstream/njoubert/csp.js/src/csp.js.txt`
- `portable/REA/upstream/njoubert/csp.js/src/discrete_finite.js.txt`
- `portable/REA/upstream/njoubert/csp.js/src/util.js.txt`
- `portable/REA/upstream/numpy/numpy/LICENSE.txt`
- `portable/REA/upstream/numpy/numpy/PIN.json`
- `portable/REA/upstream/numpy/numpy/numpy/lib/_histograms_impl.py.txt`
- `portable/REA/upstream/pandas-dev/pandas/LICENSE.txt`
- `portable/REA/upstream/pandas-dev/pandas/PIN.json`
- `portable/REA/upstream/pandas-dev/pandas/pandas/core/reshape/tile.py.txt`
- `portable/REA/upstream/rolyatmax/watercolor-canvas/LICENSE.txt`
- `portable/REA/upstream/rolyatmax/watercolor-canvas/PIN.json`
- `portable/REA/upstream/rolyatmax/watercolor-canvas/src/index.js.txt`
- `portable/REA/upstream/rolyatmax/watercolor-canvas/src/normal.js.txt`
- `portable/REA/upstream/scijs/ode45-cash-karp/LICENSE.txt`
- `portable/REA/upstream/scijs/ode45-cash-karp/PIN.json`
- `portable/REA/upstream/scijs/ode45-cash-karp/lib/index.js.txt`
- `portable/REA/upstream/scikit-learn/scikit-learn/LICENSE.txt`
- `portable/REA/upstream/scikit-learn/scikit-learn/PIN.json`
- `portable/REA/upstream/scikit-learn/scikit-learn/sklearn/metrics/cluster/_supervised.py.txt`
- `portable/REA/upstream/scipy/scipy/LICENSE.txt`
- `portable/REA/upstream/scipy/scipy/PIN.json`
- `portable/REA/upstream/scipy/scipy/scipy/stats/_entropy.py.txt`
- `portable/REA/upstream/soimy/maxrects-packer/LICENSE.txt`
- `portable/REA/upstream/soimy/maxrects-packer/PIN.json`
- `portable/REA/upstream/soimy/maxrects-packer/src/abstract-bin.ts.txt`
- `portable/REA/upstream/soimy/maxrects-packer/src/geom/Rectangle.ts.txt`
- `portable/REA/upstream/soimy/maxrects-packer/src/index.ts.txt`
- `portable/REA/upstream/soimy/maxrects-packer/src/maxrects-bin.ts.txt`
- `portable/REA/upstream/soimy/maxrects-packer/src/maxrects-packer.ts.txt`
- `portable/REA/upstream/soimy/maxrects-packer/src/oversized-element-bin.ts.txt`
- `portable/REA/upstream/soimy/maxrects-packer/src/types.ts.txt`
- `portable/REA/upstream/spencermountain/efrt/LICENSE.txt`
- `portable/REA/upstream/spencermountain/efrt/PIN.json`
- `portable/REA/upstream/spencermountain/efrt/src/index.js.txt`
- `portable/REA/upstream/spencermountain/efrt/src/pack/index.js.txt`
- `portable/REA/upstream/spencermountain/efrt/src/unpack/index.js.txt`
- `portable/Workbench.html`
- `portable/examples/field-kit/checker.png`
- `portable/examples/field-kit/ridge.gpx`
- `portable/examples/field-kit/studio.ics`
- `portable/examples/field-kit/visits.csv`
- `portable/recipes.json`
- `scripts/browser-modules.mjs`
- `scripts/build.sh`
- `scripts/check-ask.py`
- `scripts/check-atlas-browser.py`
- `scripts/check-atlas.mjs`
- `scripts/check-everywhere.py`
- `scripts/check-exchange.py`
- `scripts/check-galaxy.mjs`
- `scripts/check-infinity.py`
- `scripts/check-named.py`
- `scripts/check-packs.py`
- `scripts/check-pocket.py`
- `scripts/check-reference.py`
- `scripts/check-standalone.py`
- `scripts/check-task-app-state.mjs`
- `scripts/check-wave16-clean.py`
- `scripts/check-workbench.py`
- `scripts/checkpoint.py`
- `scripts/embed-registry.mjs`
- `scripts/export-browser-lab.py`
- `scripts/pack-everywhere.py`
- `scripts/pack-galaxy.py`
- `scripts/pack-infinity.py`
- `scripts/pack-linux.py`
- `scripts/python-3.13.5-licenses.txt`
- `scripts/stage-merge.py`
- `scripts/test_stage_merge.py`
- `scripts/validate-artifact.mjs`
- `scripts/verify-handoff.py`
- `verification/atlas-browser.log`
- `verification/atlas-check.log`
- `verification/atlas-desktop.png`
- `verification/atlas-phone.png`
- `verification/atlas-recipe-receipts.json`
- `verification/build.log`
- `verification/portable-smoke.json`
- `verification/python-unittest.log`
- `verification/route-execution-receipts.json`
- `verification/task-app-browser.log`
- `verification/worker-route-check.log`
- `worker/task-intelligence.module.js`
