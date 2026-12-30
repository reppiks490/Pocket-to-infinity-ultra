# Native exact PCM inspection

Two fixed methods recovered from W82:
- `pocket_native_pcm_audit`: per-channel min, max, integer sum, sum of squares, zero and full-scale counts; hashes of the validated file and decoded sample bytes.
- `pocket_native_pcm_compare`: compare equally laid-out, aligned WAV samples, returning exact numeric absolute differences.

Input is bounded base64 canonical RIFF/WAV signed 16-bit PCM only. Mono/stereo,
approved sample rates, no extra chunks, URLs, arbitrary file paths, other media
formats or audio synthesis. A fixed installed FFmpeg decoder must return exactly
the independently validated PCM bytes. The operations are not perceptual
loudness, music recognition, timing alignment or music-generation tools.

Run using the existing local runtime:
```sh
python -I -B portable_pcm/native_pcm.py list
python -I -B portable_pcm/verify_pcm.py
python -I -B portable_pcm/verify_pcm.py --unified
```

The verification uses tiny nonmusical numerical fixtures. No audio playback, no
network dependency, and no media or executable downloads.
