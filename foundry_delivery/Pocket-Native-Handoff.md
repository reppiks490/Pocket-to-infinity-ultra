# Pocket Foundry · Public handoff

Anyone can read these files, clone the public branch or download the ZIP without a GitHub account.

The public documentation, source, ZIP and launcher are on the [`model/foundry/T-820` branch](https://github.com/reppiks490/Pocket-to-infinity-ultra/tree/model/foundry/T-820). The running app and source ZIP share runtime revision `d98aa80940450e40c948be9a46a86c7c047bee07`.

| Deliverable | Link |
| --- | --- |
| Complete Pocket app and source | [Download ZIP](Pocket-Foundry-d98aa8094045.zip) |
| Archive integrity | [SHA-256 file](Pocket-Foundry-d98aa8094045.zip.sha256) |
| Setup, workflows and checks | [FOUNDRY.md](../FOUNDRY.md) |
| Integrated source | [pocket_foundry](../pocket_foundry/) · [root Pocket CLI](../pocket.py) · [tests](../tests/) |
| Public branch | [model/foundry/T-820](https://github.com/reppiks490/Pocket-to-infinity-ultra/tree/model/foundry/T-820) |
| Integration review | [Pull request #750](https://github.com/reppiks490/Pocket-to-infinity-ultra/pull/750) |

## What is included

Pocket's root CLI, a local browser app and MCP entry point use one execution engine and SQLite workspace. It has 15 native tools, seven workflows and 226 existing gateway descriptors. The local features cover capacity changes, revenue, market and project estimates, research, editable trackers, dashboards, subtitle timing, quizzes, silent storyboards and interactive 3D exports. Successful runs save versioned tools with replay checks. A local inbox binds acceptance to the exact approved run and recovers its receipt after a simulated lost response.

The optional planners connect to an already installed Ollama model on loopback. They draft sample workflows. Inspect and edit inputs before running them. No weights or local user data are bundled. The ZIP runs with Python 3.11 or later. Read the setup guide before selecting an optional gateway operation.

## Verification results

- Linux, Node.js 24.22.3: the complete Pocket suite passed 80 Python tests, six tool groups, manifest comparison and 83 execution plus 83 refusal checks against the recorded ledger. The suite also passed on the combined source tree with the reviewed main revision.
- Clean ZIP download: checksum, archive index and all 268 source hashes verified against Git. Independent review confirmed all 218 source pins.
- Windows, Python 3.11.9, clean extraction: all 36 Foundry tests passed. Chromium passed five browser test groups at 320, 390, 820 and 1360 pixels, including sortable reports, save and replay, pack transfer, recovery after lost local receipts, canvas preview and mesh download. No browser errors or external requests appeared in the tests.

## Scope

The shared Pocket main branch and hosted Galaxy remain as they were before this pull request. The branch and files above are publicly readable while the PR is open. Merging is the repository maintainer's next step. Gateway descriptors have varying local requirements. Cloud delivery, deployment, paid services and live trading are outside this handoff.

The ZIP is 547,577 bytes and contains all 268 first-party app and dependency files, including all 218 pinned gateway files. Its SHA-256 is `9474222bf876df8876edc64f2e3cc4aaaa187d6a4830dd5e9e60884929d616e7`.
