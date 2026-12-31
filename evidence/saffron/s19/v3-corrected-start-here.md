# Pocket to Infinity — Saffron V3 portable candidate set, corrected

This is a source-only, offline collection of 12 standalone standard-library Python tools. It replaces the initial three-tool snapshot for practical use because the document-outline empty-heading regression was corrected; the initial snapshot remains historical evidence. Original code and synthetic inputs, no third-party dependency installation or broker/provider/account actions.

## Run a candidate

Open its folder under tools/, then read README.md for its CLI and exact example. The sample input and expected output are included in every folder.

- s01 exact decimal summation diagnostics (input conversion vs arithmetic error)
- s03 missing-observation conditional mean bounds
- s05 weighted influence and concentration
- s06 civil-date coverage and overlap
- s07 explicit-offset elapsed UTC interval intersection
- s08 coverage receipt to inert CRLF CSV
- s09 typed inverse from coverage CSV
- s10 Unicode text budget matrix (length only)
- s13 corrected document outline inspector
- s14 raw RGBA grid metadata audit
- s15 synthetic silent cue coverage
- s16 opaque contrast token matrix

## Verify the complete snapshot

On a computer with Python 3.12 and Node.js 24 already available, extract this reviewed ZIP into a new folder, then run:

```sh
python3 replay.py
```

The replay verifies 78 pinned source/fixture/evidence file hashes, then copies these exact files to fresh temporary scratch for 12 fixed unit-test/example runs and seven fixed composition/oracle receipts. No network, generic tool registry, broker, user calendar, credentials, external assets or installs. The individual standalone tools do not require Node.js. The manifest maps every source to its exact original public repository commit. Composition scripts are intentionally constrained to exact pinned fixtures; the user tools accept their documented bounded data.

All candidates remain subject to integration review. Actual isolated execution and same-environment clean scratch are not clean-machine, installed Pocket invocation, live site deployment, physical rendering, accessibility certification, or trading results. The S13 correction is on an open review branch. Coverage CSV source digest labels are not authentication. Text length is not renderer admissibility; transparent color values are not opaque contrast tokens. The earlier peer review references old S13 bytes; fresh independent review of corrected bytes is pending.

Use the included sources under the original project rights; no separate license grant is asserted.
