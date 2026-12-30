# Forward change inventory

**Base:** supplied Pocket v0.22.0 source ZIP, SHA-256 `10c5495176b283df0315601e4d0dd10d20eaf055b2d300cfee09ca330ef25a13`.

Compared with that exact archive, 12 existing source files changed, 16 source/evidence files were added, and no source files were removed. The private `.openai/hosting.json` was excluded from this comparison and from the export; the archive's own SHA-256 remains the authoritative baseline identity.

## Changed files

- `.gitignore`
- `README.md`
- `TASK_ENGINE_INTERFACE.md`
- `execution-bridge/mcp_stdio.py`
- `execution-bridge/task_app.html`
- `execution-bridge/task_intelligence.py`
- `scripts/build.sh`
- `scripts/check-atlas-browser.py`
- `scripts/check-atlas.mjs`
- `scripts/check-galaxy.mjs`
- `scripts/validate-artifact.mjs`
- `worker/task-intelligence.module.js`

## Added files

- `.openai/hosting.example.json`
- `BASELINE-RECONCILIATION.md`
- `FORWARD-CHANGES.md`
- `execution-bridge/test_mcp_stdio_launch.py`
- `scripts/check-task-app-state.mjs`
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

No source file was removed. The generated `dist/`, `build-galaxy/`, and `worker/index.js` outputs are included separately in the delivered ZIP and were built from this source tree.

## Apply the patch

Verify the baseline ZIP SHA-256 first. Extract its `source/` directory into a clean target folder. Unpack `integration/forward-overlay.zip` into that folder. The overlay contains every changed or added file, and contains no deletion entries. For a Git checkout, run `git diff --check` after applying it.

The overlay does not contain the private hosting config. Keep any private `.openai/hosting.json` in place; `.gitignore` now keeps it out of normal source exports. Rebuild and rerun the commands in `BASELINE-RECONCILIATION.md` after applying.
