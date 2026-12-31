# AQ17-V2 · Media Timing & Accessibility Bridge

Dependency-free Python CLI and callable for exact cue/segment timing metadata. Convert between exact rational seconds and whole frame indices (including 30000/1001), explicitly quantize, measure residuals and cumulative rounding drift, and audit source vs quantized timeline gaps, overlaps, reversed/zero durations and order. Useful before moving synthetic duration/cue metadata between host timebases. No media, captions/text content, transcription, protected recordings, or audio processed. No network, plugin, FFmpeg, or other dependency.

```sh
python3 -I -B media_timing.py < synthetic_timeline.json
python3 -I -B test_timing.py -v
```

Example: 30,000 whole frames at rate 30000/1001 frames per second corresponds to exactly 1001 seconds. In a run of 18 adjacent one-second synthetic cues at that rate, rounding each cue duration separately gives 540 frames, while rounding the overall exact duration gives 539 frames. Independent rounding drift is exactly 540/1001 frames = 9/500 seconds. Shared endpoints instead give 539 frames and a -461/30000 second residual across the 18 cues. This is not an encoding, playback, or drop-frame timecode assertion.

## Request and units

Exactly this JSON envelope:
```json
{"rate":"30000/1001","unit":"seconds","rounding":"nearest_even","segments":[{"id":"cue-a","start":"0","end":"1/2"},{"id":"cue-b","start":"0.5","end":"1"}]}
```

rate is frames per second, rational string bounded [1/1000, 1000]; unit is seconds or frames; rounding is floor, ceil, or nearest_even (mathematical signed floor/ceil and ties to even, not ties away from zero). All numeric inputs are explicit exact strings: signed decimal integer, finite decimal, or integer/positive integer denominator. Up to 12 digits per component, absolute value ≤10^12, no exponent, float, nonfinite, negative denominator, or automatic rate guessing. When frames are selected, endpoint values must mathematically be whole integers. Cue labels are unique synthetic ASCII IDs matching [A-Za-z0-9_.:-]{1,64}; no free text. Negative values, reversed intervals and zero durations remain visible as diagnostics, not silently repaired. 1 MiB body, 500 segments, 4096-bit intermediate summed numerator/denominator budget; malformed request, duplicate JSON keys, unsupported field, limit or invalid exact input exits 2 with typed code. Regular analysis exits 0.

Callable analyze(req) accepts the same Python object and returns the result or Refusal. Rational output is a reduced string integer or numerator/denominator. Whole frame counts are integers. No binary float computations.

## Calculations

For a source time t seconds and exact frames-per-second rate r, exact frame position f=t*r. Inverse mapping is f/r. Each endpoint is independently quantized to integer q under designated rounding, residual in seconds = q/r-t. Each row reports exact start/end seconds, exact frame positions, integer start/end frames, signed endpoint residuals, exact frame duration, independently rounded duration and endpoint-difference duration. A positive source segment can collapse when integer endpoints coincide; flagged in summary.

Summary totals include only positive-duration source segments; overlaps are counted as repeated segment durations (not equal to union coverage). It reports exact total positive duration in frames, sums of independently quantized durations and endpoint differences, aggregate quantization of exact total, independent-vs-aggregate integer discrepancy, and signed drift for duration and endpoint strategies in both frames and seconds. Max absolute endpoint residual covers all segments including invalid-order and negative endpoints. Do not assume independently rounded segments can replace globally shared endpoint boundaries. No invented repair or timing changes to source.

Timeline reports compare original seconds and quantized whole frames, maintain input-order diagnostics, and calculate union coverage, overlap excess and uncovered internal gaps from sorted positive half-open intervals [start,end). Negative endpoints are included separately flagged, in coverage if duration positive. Zero/reversed intervals are excluded from union/gaps; quantization can convert reversed/positive intervals to zero. Overlap excess is total positive durations minus union; triple coverage contributes multiplicity, not number of unique pair intersections. Gaps begin/end only within the observed positive-span envelope, without assumed project duration. Summary gives signed changes in union/overlap/gap converted back to seconds. Ordering count is decreasing start among adjacent supplied rows, not a count of all inversions.

## Limits

No SMPTE drop-frame timecode, timecode labels, variable frame rates, source timeline authentication, frame interpolation, media manipulation, codec, subtitles format parsing, speech recognition, caption generation, audio/video processing or accessibility compliance certification. It is a metadata timing audit; humans still need semantic caption/accessibility review. Original algorithm based on exact Fraction arithmetic and explicit interval sweeps, with independent integer quotient and discrete-interval truth checks in test suite. No third-party source copied; no actual media or private records.
