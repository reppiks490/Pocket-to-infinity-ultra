# Offline verification and recovery

Use Python 3.12 or 3.13 with its standard library for the verifiers. Start from a clean extraction. Keep the externally provided checksum alongside the ZIP. An internal manifest alone cannot authenticate a replaced download.

```sh
python3 -I -B home_screen/verify_handoff.py
python3 -I -B home_screen/extract_home.py builds/Home --extract ../home-components
python3 -I -B home_screen/verify_forward.py ../home-components/Pocket-Infinity.html --extract ../workbench-exports
python3 -I -B pocket_forward/portable/Verify.py --archive ../workbench-exports/Pocket-Portable.zip --expected-archive-sha256 51a0b8baf0704995834cd9db87c54d7d7a165652d9428a38528cc83b05eaabf6 --smoke --desktop-smoke
```

The third command checks every named local receipt against its browser counterpart, enumerates the seven numerical comparisons and reads all embedded downloads. It creates a new directory containing the portable ZIP, Galaxy and Star Atlas. The ZIP contains the Python CLI, MCP launcher and loopback Workbench. Extract to an empty directory, then run `python3 -I -B Pocket.py math.summary --example` from that directory. Use `python3 -I -B MCPLaunch.py` as a local stdio command on a compatible host. No connector sign-in is included or required for local tools. The optional smoke test uses local loopback. All scripts must be run against reviewed, trusted files.

The Home extractor also checks the compiled index hash against the matching browser receipt. It verifies the Field data application, original workbench and typed examples before creating any files. The final two commands above export the checked portable kit and exercise its reviewed local launchers. Run the smoke test only after review, with a scrubbed environment. Both output directories must be new.

## Rebuild the Home Screen

Use a clean extraction and the recovered components above. This packaging step needs Python 3.12 with zlib and Node.js 24.22. No package manager or network access is needed. The test commands that use Chromium require Playwright for Python and an approved sandboxed Chromium browser. Point CHROMIUM_PATH at the executable. Run the browser in an isolated environment with a scrubbed environment and no public network access.

```sh
python3 -I -B home_screen/build.py ../home-components/Pocket-Infinity.html builds/Home --check
node --test home_screen/tests/*.test.mjs
python3 -I -B home_screen/tests/engine.py builds/Home/index.html --out ../home-replay.json
python3 -I -B home_screen/tests/composition.py builds/Home/index.html ../home-samples
```

The exact comparison assumes the same gzip and zlib versions. Build into a new folder with no `--check` option when intentionally changing the UI, then generate new receipts.

To reproduce the outer handoff from Git, use the exact source revision in REVISIONS.json. The packaging command takes a verified Home folder, an existing empty external directory and the label from REVISIONS.json. Run `python3 -I -B home_screen/package.py PATH_TO_HOME EXTERNAL_FOLDER Home-02`, replacing the label for a newer source tag. The two earlier archive inputs under field_delivery and pocket_delivery are already pinned in that Git revision. Extracted handoffs include all their required project files. No archive history downloads are needed to run or rebuild the app from an extracted handoff.

## Independent rebuild

Use an isolated temporary copy of the included `pocket_forward` tree with no secrets, no network and no existing output folders. Its original build replaces its own generated dist and build folders. Never run it on a directory holding other work. The reference run used Linux, Node 24.22, Bash, and Python 3.13 for packaging. There is no dependency install or live deploy command. The original baseline portable archive is included under `baseline`.

```sh
cd pocket_forward
POCKET_HOSTING_CONFIG=.openai/hosting.example.json bash scripts/build.sh
python3 -I -B scripts/pack-everywhere.py
python3 -I -B scripts/pack-infinity.py
python3 -I -B ../home_screen/verify_forward.py build-galaxy/Pocket-Infinity.html
python3 -I -B scripts/check-pocket.py --baseline ../baseline/Pocket-720-Portable.zip --examples build-galaxy/evidence/files
python3 -I -B scripts/check-named.py
python3 -I -B scripts/check-packs.py
python3 -I -B scripts/check-standalone.py
python3 -I -B scripts/check-wave16-clean.py
node scripts/check-galaxy.mjs
node scripts/check-atlas.mjs
node --test scripts/verify-task-intelligence-worker.mjs
```

Browsers and independent reference tests use the host's permitted test tools. The reference environment provided Python 3.12, Playwright, sandboxed Chromium 156, NumPy, pandas, SciPy and scikit-learn. See `reports/home/forward/reference.json` for measured versions and comparator limits. Point CHROMIUM_PATH and POCKET_CHROMIUM_PATH at the approved Chromium binary. Node's Playwright must be resolvable for the state test. No package installations are performed. Built-in test input is synthetic. With loopback available inside an isolated environment, continue from the temporary copy.

```sh
(cd execution-bridge && python3 -I -B -m unittest discover -q)
node scripts/check-task-app-state.mjs
for part in atlas-browser workbench everywhere infinity ask reference exchange
do
  python3 -I -B "scripts/check-$part.py" || exit 1
done
```

Keep reports from different revisions separate. The seven numerical differences are identified by tool name and compared by the original browser runner using tolerances recorded in its receipt. Historical reports inside prior source trees describe their original releases. Current execution receipts live under `reports/home`. Reruns of wall time and human-facing timestamps can differ. External providers were never authorized by these tests. A browser size simulation gives no assurance of support on a specific phone.

## Licenses

Keep all source notices with their corresponding assets. The embedded Pyodide distribution, its integrity pin and runtime notices live under `pocket_forward/browser-runtime`. The offline library preserves upstream source archives and license metadata separately from local rewritten tools. Downloaded third-party code stays inert. Consult `field_atlas/data/SOURCES.md` and the bundled licenses for derived data and attribution. A successful execution receipt grants no new license, network or account rights.
