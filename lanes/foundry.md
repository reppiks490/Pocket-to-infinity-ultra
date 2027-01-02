# Foundry · T-820

**Status** — Local application, source, public handoff and historical design files are published on the public `model/foundry/T-820` branch. Integration review is open. No deployment or live action.

[Public package directory](../foundry_delivery/README.md) · [Sanitized public handoff](../foundry_delivery/Pocket-Native-Handoff.md) · [Historical standalone prototype and design](../foundry_delivery/archive/) · [Pull request #750](https://github.com/reppiks490/Pocket-to-infinity-ultra/pull/750). Anyone can read the public repository, clone this branch and download its ZIP without a GitHub account.

[Download the complete ZIP](https://raw.githubusercontent.com/reppiks490/Pocket-to-infinity-ultra/aed9de126c145daa56859fc9934c67ae1809bef4/foundry_delivery/Pocket-Foundry-d98aa8094045.zip) · [SHA-256](https://raw.githubusercontent.com/reppiks490/Pocket-to-infinity-ultra/aed9de126c145daa56859fc9934c67ae1809bef4/foundry_delivery/Pocket-Foundry-d98aa8094045.zip.sha256) · [Run guide](https://github.com/reppiks490/Pocket-to-infinity-ultra/blob/d98aa80940450e40c948be9a46a86c7c047bee07/FOUNDRY.md) · [Source](https://github.com/reppiks490/Pocket-to-infinity-ultra/tree/d98aa80940450e40c948be9a46a86c7c047bee07) · [Changed source paths](https://github.com/reppiks490/Pocket-to-infinity-ultra/compare/8eccbf8accd75897d6ab3f2a793e264984e1e885...d98aa80940450e40c948be9a46a86c7c047bee07)

| Reference | Value |
| --- | --- |
| Starting revision | `8eccbf8accd75897d6ab3f2a793e264984e1e885` |
| Application and package source | `d98aa80940450e40c948be9a46a86c7c047bee07` |
| Archive commit | `aed9de126c145daa56859fc9934c67ae1809bef4` |
| ZIP | `Pocket-Foundry-d98aa8094045.zip` · 547,577 bytes · 269 entries |
| SHA-256 | `9474222bf876df8876edc64f2e3cc4aaaa187d6a4830dd5e9e60884929d616e7` |

The ZIP contains the complete local application, launcher, tests, pinned Pocket dependencies and source. Its responsive UI runs through the local Python service. It is not a phone installer. Use a trusted Python 3.11+ environment. Preserve LF in pinned sources. On Windows, extract and open **Start-Pocket.cmd**. For other platforms see the run guide.

## What changed

The root `pocket.py` now exposes `foundry` for the local browser, CLI and MCP. The `pocket_foundry/` package adds a SQLite workspace, dependency execution, reviewed delivery to a local inbox, versioned tools and replayable packs, 15 native operations and seven editable workflows. The existing gateway exposes 226 more descriptors, subject to local requirements. No registry changes. Tests are in `tests/test_foundry*.py` and `tests/foundry_browser.py`. Rebuild using `scripts/package_foundry.py` at the source revision. Distribution files live in `foundry_delivery/`. `TASKS.md`, `ROSTER.md` and this entry record ownership.

## Receipts

- Rebuilt from the same source twice and compared both ZIP hashes. Downloaded the archive and companion checksum from the archive commit, verified CRC, the exact file set, all 268 source hashes and the source revision. Extracted into an empty directory and checked the files again.
- Windows, Python 3.11.9, clean download. `python -I -B -X utf8 -m unittest discover -s tests -p "test_foundry*.py" -v` passed 36 tests. `python -I -B -X utf8 tests/foundry_browser.py` passed in Chromium at 320, 390, 820 and 1360 pixels. Checks included dashboard sorting, handoff recovery, receipt download, saved tool replay and pack transfer, changed capacity, history, literal notes, 3D preview and OBJ download. No page errors or outside browser requests in this test.
- Linux, isolated network namespace, Node 24.22.3, archived source. `bash tests/verify.sh` passed 80 Python tests, six offline tool groups and manifest comparison. All 83 executions and 83 negative controls matched the existing ledger. Use the recorded Node version for byte comparison. On the unchanged base with Node 22.22.0, two calculus output hashes differed. Use a native Linux filesystem for the restore and file-type tests.
- Optional live loopback check on the clean download. One preinstalled Qwen 2.5 0.5B model under Ollama produced a catalog-constrained sales dashboard draft with the built-in reconciliation template. A separate run verified a synthetic total of 480. Generated plans require review. No model files or saved projects are included.

- Also verified the combined tree of archive commit `aed9de126c145daa56859fc9934c67ae1809bef4` and main `d3383982a664684168e8a854f553d3958859be22` without updating main. The combined tree `4bd36bf80d5801a387be749de7d3f41017ce2586` passed the same Linux suite, including all 80 tests and the 83 positive and 83 negative ledger comparisons.
- Independent review checked all 268 bundled files against Git blobs and all 218 gateway pins. No outstanding release blockers in the reviewed scope.

## Next owner

The Pocket integration owner can review the branch, run the recorded checks with current main and add the launcher to the shared Home surface. Hosted Galaxy, external delivery and platform packaging remain separate. No public service, paid API, external model, live account or trading integration was activated.
