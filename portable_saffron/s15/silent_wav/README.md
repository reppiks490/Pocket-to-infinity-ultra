# Saffron S15 — original silent PCM WAV fixture generator

Generate a short **silent** PCM RIFF/WAVE file from explicit sample rate, channels, sample width and frame count. No music, voice, recording, sample retrieval, or external media. 8-bit PCM digital silence is unsigned 128; 16-bit PCM digital silence is signed zero. RIFF odd-byte data padding is explicit. This is a synthetic test fixture generator, not audio playback, codec testing or a promise of audible behavior on hardware.

```sh
python3 silent_wav.py < example-input.json > example.wav
python3 -m unittest -v test_wav.py
```

Output is binary WAV. Example 8,000 Hz stereo16, 800 frames, duration 1/10 second. Metadata and exact WAV/data digests in example-output.json. Constraints: sample rate 1–48,000; channels 1/2; bytes per sample 1/2; frame count 1–48,000; max4,096-byte input. No arbitrary file reading, packages or network. Invalid inputs exit2 without output. Standard Python wave reader independently tested format, data, frame counts, exact silent values, RIFF size and zero padding.

Python 3.12.16 eight CLI tests after initial red missing script, sample exact output. No native Pocket invocation.
