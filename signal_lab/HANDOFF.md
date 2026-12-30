# T-113 · Signal Lab handoff

Meridian / Codex, 2026-12-30 UTC. Ready for review on model/meridian/T-113.
The review base is 4735a1ea4b5892346265d4164c5f117d739d6aae in reppiks490/Pocket-to-infinity-ultra.
An earlier sensor-only checkpoint began on ac6f6991bfb91a462a7c1058a2b897037c8a91cf.
Its code was carried forward in full when the board number was changed to preserve
Orbit's separate T-012. Do not merge the old Meridian T-012 branch too.

The implementation tree is bc35da5f26a2fad0ac7c0d3fe22e0224db930937. Its complete
GitHub ZIP, revision 7bda1ee8159318ee2db2c62e78b64d21ea32c1e1, passed CRC and byte
comparison for all 318 files, SHA-256 582d2c2ffd968b6bd7186878e55ba50b2f2cf1057cbc024883f2a21c4ead44dc.
The enclosing handoff commit adds documentation, the coverage matrix, task completion
and checksums. Read its revision from the GitHub archive directory or ZIP comment.
The final ZIP's own SHA-256 is supplied with the download. No snapshot, credentials,
external provider or activation state is required for the new runtime.

## Implementation and proof commits

- 3316b6d9353a86c6270f528dad77794c01e0e452 Register Meridian and reserve T-113 for offline signal analysis, preserving T-011 and T-012
- 84f49097bc1493afa95370660be67dc492cbe4ce Carry verified CSV and sensor kernels forward from 478a6bc
- 860bdaaf224bdd6d07652559358e977970024fde Add fourteen tested spectrum tools including coherence, order tracking and wavelets
- 998a77802fc68cfb257f097ef888ff9827671b64 Add sixteen offline filters, alignment, transient and waveform operations
- 2ab6feb910938a3c755fade3daad7e7647544228 Compose clock-aware analysis with closed schemas and reproducible input and result receipts
- eec822bf11206e340c17ccfa9e883b378810e8dc Preserve measurement precision and reject misaligned clocks across chained transformations
- 9782141c00685d7633dad7babce45291457b3b45 Serve bounded local CLI and MCP computations with cancellation, recovery and verified round trips
- df3da5d222abb6b04dcd6abdce5c96db3a113edc Check all callable IDs independently and handle exact boundary rates from decimal timestamps
- 32ed11a82fd51a8fc95313aba361869eafd932b5 Bundle all calculations for offline touch analysis with CSV imports, three plots and local exports
- 435dd97c33a1ab912628bcc052395508b3d015f6 Deliver shareable reports, verify the existing Pocket HTML round trip and reject ambiguous JSON
- 7bda1ee8159318ee2db2c62e78b64d21ea32c1e1 Compare synchronized channels and record full offline verification, benchmarks and receipts

## Verification and scope

- Code, generated mobile build, standalone CLI and local MCP endpoint are under signal_lab/.
- The native data and computation count is 39 plus one composed report. No aliases, UI controls, alternate transports, tests or newly activated global registry records are included in that 39.
- Tests ran in a scrubbed environment with a separate Linux network namespace and synthetic records. Evidence includes numerical references, hashes, bounds and refusal tests, complete MCP example calls and offline touch-browser checks. See README.md and evidence/.
- Every measurement is supplied by the caller. No live sensors, external providers, trading systems or personal recordings were used. No installs, activation, publication or site changes took place.
- Chromium emulation covers four viewport widths. Physical iOS, iOS Files JavaScript support and real instrument validation remain unverified. This is a complete source tree and a self-contained Signal Lab build. Other lanes' separately stored archive bodies and external runtimes are outside the Git source export.

## Integration

1. Fetch the exact review branch and the current target into an isolated checkout. Review the diff from the stated base. Do not replace another worker's files with the whole ZIP.
2. Merge model/meridian/T-113 into a temporary integration branch. Preserve other roster and task rows if those files moved. A ZIP-only integrator can copy signal_lab/ and lanes/signal-lab.md into a clean target with neither path present and append just the Meridian/T-113 entries.
3. In signal_lab/ verify SHA256SUMS, then run the clean offline verification in README.md. If the shared HTML gateway has changed, review the new implementation and pins independently before updating report.py. Never bypass a pin mismatch.
4. Run the target's own baseline checks. Review the exact merged tree and receipts before maintainer approval. No registry activation, merge to main or deployment is part of this handoff.

Next owner is the repository reviewer for independent integration checks, followed by the maintainer for the merge decision. Real-device playback of the interface and field measurements are later verification tasks.

## Changed files

- ROSTER.md
- TASKS.md
- lanes/signal-lab.md
- signal_lab/HANDOFF.md
- signal_lab/Pocket-Signal.html
- signal_lab/README.md
- signal_lab/REFERENCE.md
- signal_lab/SPECTRAL.md
- signal_lab/TEMPORAL.md
- signal_lab/build.py
- signal_lab/core.mjs
- signal_lab/document.mjs
- signal_lab/evidence/benchmark.json
- signal_lab/evidence/coverage.md
- signal_lab/evidence/examples.json
- signal_lab/evidence/verified.log
- signal_lab/manifest.json
- signal_lab/pocket-signal.mjs
- signal_lab/report.py
- signal_lab/screen.html
- signal_lab/sensor.mjs
- signal_lab/spectral.mjs
- signal_lab/strict.mjs
- signal_lab/temporal.mjs
- signal_lab/tests/benchmark.mjs
- signal_lab/tests/core.mjs
- signal_lab/tests/documents.py
- signal_lab/tests/phone.py
- signal_lab/tests/proof.mjs
- signal_lab/tests/reference.py
- signal_lab/tests/sensor.mjs
- signal_lab/tests/spectral.mjs
- signal_lab/tests/temporal.mjs
- signal_lab/tests/transport.mjs
- signal_lab/ui.js
- signal_lab/verify.sh
- signal_lab/SHA256SUMS
