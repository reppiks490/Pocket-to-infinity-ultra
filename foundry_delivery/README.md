# Pocket Foundry downloads

This public repository contains the runnable app and complete Pocket source ZIP. A GitHub account is not required to read these files, clone the public branch or download the ZIP.

## Start here

- [Download the Pocket Foundry application and source](Pocket-Foundry-d98aa8094045.zip)
- [Verify the archive checksum](Pocket-Foundry-d98aa8094045.zip.sha256)
- [Open the setup guide](../FOUNDRY.md)
- [Read the public handoff and test results](Pocket-Native-Handoff.md)
- [Browse the current Foundry branch](../pocket_foundry/)
- [Read the pull request](https://github.com/reppiks490/Pocket-to-infinity-ultra/pull/750)

The ZIP has 269 entries, including SOURCE.json and 268 first-party app and dependency files. These include all 218 pinned gateway files. It has SHA-256 `9474222bf876df8876edc64f2e3cc4aaaa187d6a4830dd5e9e60884929d616e7`. The download is about 548 KB. Extract it and open **Start-Pocket.cmd** on Windows. Other platforms need Python 3.11 or later. See the guide for the optional browser test requirements.

The app uses local SQLite storage. It bundles no personal database, saved project, model weights, credentials, system Python or third-party packages. Optional on-device planners only work with an installed local Ollama model. The existing 226 gateway descriptors have individual platform and package requirements.

## History and design

- [Early standalone browser exploration](archive/Pocket-Foundry-Prototype.html). Preserved as a reference to the preceding design work.
- [Earlier product proposal](archive/Pocket-Platform-Design.md). Marked as a historical design note because the integrated implementation has since been built.
- [Sanitized concept handoff](archive/Pocket-Foundry-Concept-Handoff.md). Describes the original proposal's state without personal workspace paths or private work logs.

For the current implementation, use the setup guide, public handoff and pull request linked above.
