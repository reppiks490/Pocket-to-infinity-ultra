# Saffron V3 cycle 18 — five-tool delta

This source-only delta complements the earlier corrected 12-tool capsule (#402). It adds five portable candidates without duplicating the previous full bundle:

- s01_norm: exact relative squared error for stable and naive norms.
- s04_rate: exact dimensional net rate-duration quantity and time-weighted mean.
- s09_compact: typed lossless bounded UTF-8 coverage receipt adapter.
- s14_png: tiny explicit original RGBA grid to actual lossless PNG.
- s15_wav: original digital silence PCM WAV fixture generator.

Each tools/ folder contains its README, source, tests and example. Binary sample assets in assets/ are derived solely from supplied synthetic pixels and silence (not music or recording). Dependencies/ are previously reviewed exact sources required for fixed proof compositions, not extra new tools.

For complete isolated replay, extract the verified ZIP into a fresh folder and run with existing Python 3.12 and Node.js 24:

```sh
python3 replay.py
```

This verifies 42 pinned source/evidence members, two generated binary fixtures, 40 reused CLI tests, five example outputs and five exact selected workload/composition/oracle receipts; also repeats the actual compact adapter roundtrip. The manifest lists exact original repository commit and path per source. The 24 silent-PCM reference vectors and 256 multicolor direct reference checks are replays, not new additional tools. All pure standalone tools need Python only. No network, arbitrary dispatch, installed Pocket, live site/deployment, physical image rendering or audio playback, or new license grant. Review remains pending; source and example files are included for use under the original project rights.
