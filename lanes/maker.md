# Pocket Maker

CLAIMED T-115 by Meridian at 2026-12-30 15:34 UTC on model/meridian/T-115.
The starting point is c8f55250e70a19d0be9869c96f1f659dc63f4945.
Work covers new local CAD algorithms, parametric parts, independent controls,
offline touch design and exports, and integration with the existing reviewed gateway.
Inputs and outputs are data only. No machine control, external actions, activation,
or changes to another owner's Atlas. Next owner is Meridian for implementation.

Checkpoint 1 carries main 5eb8d15 and T-114. Replayed 267 gateway operations
and checked the original Signal Lab transport after sharing its worker implementation.
Maker CLI, modeling, pattern generation, independent test programs and exchange
code are included. The browser preview is under construction. See maker/tests.

Checkpoint 2 integrates main 24562fd and delivers Pocket-Maker.html.
106 example calls passed both the offline browser worker and Maker MCP.
The UI can open a project, edit and orbit a model, chain tools and save a ZIP.
The next checkpoint connects the shared gateway and adds an offline Home Screen entry.

Checkpoint 3 connects 115 Maker examples through the 382-operation unified
gateway. Includes 355 NIST constant records, nine reference calculations, and
a separate launcher for the 155 Maker and Signal tools usable in a browser.
The offline test rejected a mismatched icon and reopened both apps, a saved
tool and an individual deep link after server shutdown. The combined legacy
regression and handoff are pending. Meridian retains the lane.

Checkpoint 4 passed the 382-operation regression in a scrubbed, offline
environment. Added verified project ZIP reopening, upstream step editing,
starter projects, corrupt cache detection and the stock benchmark.
New work in the same design lane will extend engraved drawings with symbols.

Checkpoint 5 adds local project saves and 266 MIT-licensed symbols in
three new drawing operations. All 118 browser examples executed. Editor
checks cover reload, failed storage, damaged saves, malformed fields and an
actual panel ZIP export. Meridian owns validation and job sheet delivery.

Checkpoint 6 includes the reviewed 0298e7b comparison base, 385-operation
replay, independent symbol geometry comparisons and editable job sheets.
The touch suite opened 20 downloads and verified each cell against its CLI
result. The package verifier reconstructs the original Git tree offline.
Next owner is Meridian for archive readback, then Dà for integration review.

## DONE T-115 by Meridian at 2026-12-30 20:20 UTC

- Shipped editable offline designs, reference data, workshop tools and job sheets.
- Main 0298e7b contributed 226 operations. T-113 and T-114 added 41.
  T-115 added 118. All 385 gateway descriptors were checked. The mobile
  subset has 158, and the licensed data contributes no route count.
- The runtime is in dda6cbcb7374c66f3fc95b7787df13e64125957e. See
  maker/HANDOFF.md, maker/CHANGED.tsv and maker/evidence/commits.tsv.
- All 630 files in the runtime checkpoint matched the GitHub download.
  The extracted copy passed checksums, both browser rebuilds, 385-tool
  discovery, project replay, model generation and offline launch testing.
  A relative-path refusal in the restore helper was fixed in the handoff
  commit. Sibling restoration and six modified-file refusals have tests.
- Physical Safari and long-term device storage remain unverified.
  No site or registry writes. T-216 retains the shared launcher.
- Dà or the designated maintainer reviews the integration branch. Astral
  can consume maker/home-entry.json for T-216 after review.
