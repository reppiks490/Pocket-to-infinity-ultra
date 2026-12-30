# T-115 · Pocket Maker integration handoff

[Use Maker](README.md) · [Exact changes](CHANGED.tsv) · [Test results](evidence/verified.json) · [Gateway regression](../portable_unified/VERIFICATION.json) · [Route inventory](evidence/routes.tsv)

## Revision and ownership

Meridian worked in isolation on `model/meridian/T-115`. The original T-115 parent is `c8f55250e70a19d0be9869c96f1f659dc63f4945` (T-114), which includes T-113 `2c889032576cbe7e5c26627fe9369b0c37547ad7`. The exact comparison base is GitHub main `0298e7b93f4df5295488bb61143e118a912b7d12`, tree `777b0b5d687350040b55f8355afe9d6cb9433e8d`. It includes the independent W82 sequences pack. No live deployment, account access for tools, global catalog flip, software install or activation of the large archive occurred.

The GitHub source ZIP's root includes the tip commit ID. GitHub also puts the commit ID in the ZIP comment. [Commits](evidence/commits.tsv) gives the preceding revision history unique to this contribution. The ledger stops before its own commit. Use the external ZIP hash to check the transfer. The internal file hashes establish consistency and cannot establish who sent the ZIP.

The important development checkpoints are as follows.

| Commit | Delivered |
| --- | --- |
| `b8395cb4c507f98d672949b31ad34130deb4a0e5` | CAD kernels, worker, model exchange and 267-route integration baseline |
| `3786b4084042083730e58397165bbb3972074af5` | Main through 24562fd merged without overwriting other lanes |
| `a8123e939ddf9bfc6f9e770a2087d879cf62d376` | 106-tool offline workbench and four bundled stroke fonts |
| `b7943185684a1b03fc2e98f86bd6245ee45632e2` | Engineering reference and initial Home Screen candidate |
| `ea9d3793137fbefb6a4ab8e66227aa35ff9961cc` | 382-operation regression, project replay, benchmark and cache repair |
| `276a2e28b4a5f5c0dbd3831e64f99c95e3215004` | Symbol library, three sign and panel tools, visual editor and local saves |
| `6aa3e9673c4907921816a4734cbfbcd580bbeeaa` | Main through 0298e7b merged |
| `dda6cbcb7374c66f3fc95b7787df13e64125957e` | Job sheets, final runtime, verified offline base recovery and regression evidence |

## Coverage

The gateway covers 20 reviewed groups, all local. Main contributed 226 exact descriptors. This branch adds 40 Signal Lab calculations and workflows, one composed HTML route and 118 Maker operations. The total is **385**. All 248 T-114 descriptors remain identical. The 137 additional names relative to T-114 include 19 supplied by other contributors on main. Standalone W82 packs, the historical Pocket registry and other sessions have separate counts. Do not add them to these totals without reconciling tool identities.

The mobile launcher exposes **158** of those same names. It embeds both complete browser builds and verifies the static launch assets before advertising availability offline. The Python-assisted `lab.document` is gateway-only. The 266 vector symbols, 355 constant records, 4 typefaces, 10 projects, export choices, caches, aliases, repeated calls and benchmark cases add zero routes.

## Check or restore the original

From an untouched extraction, run these commands with Python 3.12. The last command creates a **new sibling directory**. Skip that line if you only need verification.

```sh
python3 -I -B maker/verify_delivery.py
python3 -I -B maker/tests/delivery.py
python3 -I -B maker/verify_delivery.py --extract-base ../original-0298e7b
```

[evidence/base.json](evidence/base.json) contains each original path, SHA-256 and mode. It includes the original bytes of all nine changed base files as compressed data. The other 492 are present unchanged in the ZIP. Recovery verifies each byte stream and reproduces the Git tree identifier before writing anything. It never checks out over the working source. Git history, local caches and secrets are outside the snapshot. The [previous archive receipt](evidence/download.json) records the runtime checkpoint downloaded from GitHub before the final handoff revision.

## Repeat the tests

The runtime browser builds are complete HTML files. Standalone CLI and MCP require Node 22 or newer, with no npm packages. Python 3.12 and Node rebuild the checked-in HTML. The optional full Maker suite adds preinstalled NumPy, SciPy, Playwright, Chromium and Poppler's pdftotext. The wider gateway exercises the dependencies in [its own guide](../portable_unified/README.md). The evidence identifies tested versions. Run in a clean environment with no keys or private data. No package manager is needed for the browser or Maker CLI.

```sh
python3 -I -B signal_lab/build.py --check
python3 -I -B maker/build.py --check
python3 -I -B maker/verify.py
python3 -I -B maker/verify.py --full
sh signal_lab/verify.sh --full
python3 -I -B portable_unified/verify_unified.py
```

The full browser checks use a temporary loopback fixture. For the Linux isolation used in the recorded run, set PATH to the reviewed runtimes and system tools. Create an empty HOME and TMPDIR, use `env -i` with only those paths and LANG, then prepend `unshare --user --map-root-user --net` to each command. Add `--isolated` to the Maker full suite inside that fresh namespace to enable only loopback. It requires the system ip utility. Tests use synthetic data. [Job-sheet checks](tests/sheets.py) compare downloaded tables with the CLI, including spreadsheet formula escaping. [Editor checks](tests/editor.py) cover storage denial, invalid edits and recovery. [Home checks](tests/home.py) shut the server down, reopen both apps, test deep links and block corrupt assets. [Signal log](evidence/signal.txt) and [stock evidence](BENCHMARK.md) give separate results and limitations. These measure computation and interaction outcomes. No model-versus-model, real inventory or financial benefit is claimed.

## Integrate with the shared Home Screen

Astral owns the T-216 launcher. The independent [home-entry.json](home-entry.json) advertises tool IDs, labels, descriptions, pack and relative start path. Keep the five files under `maker/launch/` together. Link to `maker/launch/index.html#mark.panel`, replacing the suffix with an indexed ID. Serve the static directory on an approved HTTPS origin with the normal JS, manifest, HTML and image MIME types. Keep its service worker scoped to that folder. If embedding the apps in another host, the outer host must cache its own assets. Current hosting and the live site are untouched.

iPhone and iPad users need a Safari HTTPS page to install an offline Home Screen copy. After a future approved deployment, wait for **Available offline**, use Safari **Share → Add to Home Screen**, open the icon once online, then test in airplane mode. The downloaded source ZIP is for transferring and merging the project. A Files preview cannot install the web app. Physical iOS, OS share sheets and long-term browser storage retention still need device validation. No private connector state should be bundled or saved in a project.

## Merge without losing parallel work

1. Use a review branch from the receiving account's current main. Fetch the T-115 branch from the owner's repository. Confirm the reviewed tip against the ZIP ID or select the exact SHA supplied alongside it.
2. Inspect the comparison to the base and run the verification above on the unmodified source. T-115 already includes the Signal Lab and T-114 changes. Review those contributions once.
3. Merge the reviewed tip with a normal non-fast-forward merge on the review branch. If main moved, preserve newer board entries and adapters. Reconcile the manifest, per-group counts, source pins and report pins against reviewed inputs, then rerun all affected tests. Avoid wholesale replacement of shared files. The historical snapshot verifier applies to this exact handoff.
4. With only a ZIP, restore the base to a fresh sibling, compare it with the unpacked upgrade and apply the files listed in CHANGED.tsv on an isolated branch. Merge modified files against the restored base. Do not copy over an independently modified checkout.

```sh
git fetch https://github.com/reppiks490/Pocket-to-infinity-ultra.git refs/heads/model/meridian/T-115
git rev-parse FETCH_HEAD
git diff --stat 0298e7b93f4df5295488bb61143e118a912b7d12 FETCH_HEAD
git switch -c review/pocket-maker main
git merge --no-ff --no-commit FETCH_HEAD
```

Dà or the designated integrator owns review and merge. Astral owns optional Home Screen integration after review. Deployment, hardware control, account connections, paid calls and machine operation remain outside this delivery.

## Rights

Retain the Feather [MIT notice](symbol_data/LICENSE.txt) and the Hershey [font terms and acknowledgements](letter_data/LICENSE.txt). [Symbol provenance](symbol_data/source.json), [font provenance](letter_data/source.json) and the [NIST source record](reference_data/source.json) include pinned sources and hashes. Only passive data is incorporated. The optional `symbol_data/verify_source.py` accepts the original upstream archive for provenance checking. Normal rebuilds and tests use the bundled data alone. Project-owned work follows the repository's terms. No additional rights are granted for third-party material.
