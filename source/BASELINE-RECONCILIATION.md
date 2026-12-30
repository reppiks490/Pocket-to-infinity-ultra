# Pocket v0.22.0 baseline and forward work

## Exact baseline identity

The supplied Dropbox ZIP has no Git history for the project source, so it has no upstream Git commit to name. Its exact source revision is the archive digest below. The local Git commit in this export records the reconstructed working tree and forward changes; it is not represented as an upstream commit.

| Item | Verified value |
|---|---|
| Source ZIP size | 50,468,112 bytes |
| Source ZIP SHA-256 | `10c5495176b283df0315601e4d0dd10d20eaf055b2d300cfee09ca330ef25a13` |
| Source file manifest SHA-256 | `3535da7ed433e1267d86899c948e87cc2f9199e2239171f49a83f92cbe1e748e` |
| Inner portable ZIP SHA-256 | `6a6150640e2f6fd649e450e98b1b944b1ce1c52a4718d85829e12aa675ce360b` |
| Forward portable build SHA-256 | `0813f93d210b4cb08a49dcdc377dbf02a22e8f8c5df5e932f9014fe5e95d8121` |
| Forward Worker build SHA-256 | `9b50ac297edf434d9e06191b77e98878c7ab35c1384c4a60483af1c41212e243` |
| Route identities in baseline | 720 unique routes |
| Local computations | 484 |
| Public read operations | 236 |

The source manifest covered 1,007 files; all listed digests matched during import. The portable archive contains 132 files and its internal SHA256 manifest verified. Account specific hosting configuration was kept outside this export. `hosting.example.json` is the safe offline build template.

## Forward changes

- Made the Worker build succeed without a private host config. An explicit `POCKET_HOSTING_CONFIG` can select a reviewed local config; otherwise the build uses the local config when present or the sanitized example when it is absent.
- Removed the embedded live project identifier from build validation. Validation now checks the project ID shape and MCP capability.
- Corrected the root README from stale 686 / 450 figures to the verified 720 / 484 / 236 distribution and marked the old v23 task-engine notes as historical.
- Fixed the isolated source-root MCP launcher path and tested a real `math.summary` invocation through `pocket_execute`.
- Added per-route execution receipts to `scripts/check-galaxy.mjs`. The receipt records the 720 routes, hash-only inputs and results, verified local executions, public plan-only status, fixture checks and refusals.
- Improved the generated task app with explicit full-data export and opt-in local persistence, including clear/reset behavior and storage-failure reporting.
- Fixed two stale Atlas browser-harness assumptions: extracting the actual inline script and choosing the exact guided-tour button. The Atlas desktop and mobile check now passes.

No route was added, renamed, aliased or removed. The reconciled total remains 720 = 484 local + 236 public. Local route execution evidence is produced by the Worker harness; public operations are only planned and were not dispatched.

## Verification

- Baseline portable archive: integrity verified; 720 routes listed; 484 local and 236 public; three local samples and one two-step local workflow executed; malformed and unsafe calls refused; public execution count 0.
- Full Python suite: 3,151 tests passed, one intentional skip.
- Isolated root MCP invocation: `pocket_execute` executed `math.summary` and returned mean 4 for `[2,4,6]`.
- Worker route harness: all 720 plans passed; all 484 local routes executed; 236 public routes stayed plan-only; 283 expected-output fixtures matched; malformed and unauthorized invocations were refused for those 283 fixtures.
- Built portable archive: its exact SHA-256 and isolated MCP smoke result are recorded in `verification/`.

The receipts establish execution in this local environment. They do not claim public-provider availability, external host installation, paid service access, or live-site deployment.

## Changed-file inventory

The exact source diff is listed in [FORWARD-CHANGES.md](FORWARD-CHANGES.md). It was calculated against the supplied source archive after excluding only the private `.openai/hosting.json`. There are 12 changed source files, 16 added source/evidence files, and no removed source files. A privacy-safe overlay with those changes is included at `integration/forward-overlay.zip` in the delivered ZIP.

## Rebuild

Requirements: Python 3.10+ and Node.js 24. No third-party Python packages are required for the local task CLI and portable runtime.

```sh
bash scripts/build.sh
node scripts/check-galaxy.mjs
(cd execution-bridge && python3 -I -B -m unittest discover -q)
python3 -I -B portable/Verify.py --archive build-galaxy/pocket.zip --expected-archive-sha256 "$(sha256sum build-galaxy/pocket.zip | cut -d' ' -f1)" --smoke
```

These commands build and verify local artifacts only. They do not deploy the Worker or alter the live site.
