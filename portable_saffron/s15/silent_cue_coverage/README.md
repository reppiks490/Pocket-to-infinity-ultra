# Saffron S15 — synthetic silent timeline cue coverage

Check exact union of half-open cue ranges on an explicitly supplied frame-count and sample-rate timeline. Reports covered, overlapping and uncovered frames, exact rational seconds and uncovered gaps. Multiple overlapping cues never inflate covered duration; touching intervals do not overlap. This is **synthetic silent PCM metadata**, not audio creation, playback, caption text recognition, caption quality or media decoding. No copyrighted material or external recordings.

```sh
python3 cue_coverage.py < example.json
python3 -m unittest -v test_cues.py
```

Example 48,000 frames at 48,000 Hz, cues [0,24000) and [12000,36000): coverage 36,000 (3/4 s), overlap 12,000 (1/4 s), uncovered 12,000 (1/4 s). Caller supplies frames and sample rate; no claim that a file's metadata is authentic. Bounded frame count up to 1 billion, sample rate up to 384,000, 128 unique cues, 65,536 byte input. Integer boundaries, no out-of-range or reversed intervals. Empty cues allowed. Exit 2 on invalid input. Standard library, no network.

Python 3.12.16: eight actual CLI subprocess cases passed after missing-script red, overlap, touching, empty, single frame, invalid spans, duplicate IDs and invalid types/rate. No native Pocket invocation or project suite.
