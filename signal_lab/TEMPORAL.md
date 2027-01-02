# Time-domain processing in Signal Lab

Sixteen first-party operations work on local numeric arrays. They share the same closed contracts in the browser and the local host. Use the validated Signal Lab dispatcher or workflow functions. The exported kernel list is an internal implementation detail. No dependency downloads or device access are required.

## Example workflow

A sensor records a sustained high reading and one isolated spike. First regularize its clock, then despike and count intervals with hysteresis. The input below is a Signal Lab workflow array. References use zero-based step positions.

```json
[
  {"id":"signal.resample","args":{"times":[0,1,2,3,4,5,6,7,8,9.1,10],"values":[0,0,99,0,0,5,6,5,0,0,0],"sampleRate":1,"maxGap":1.2}},
  {"id":"signal.hampel","args":{"values":{"from":0,"field":"values"},"radius":2,"threshold":3}},
  {"id":"signal.events","args":{"values":{"from":1,"field":"values"},"high":5,"low":1,"minSamples":2}}
]
```

The repair removes the spike at index 2. One interval begins at index 5 and ends immediately before index 8, with maximum 6. Inspect the returned repair indices before accepting this type of correction. Use the raw trace to confirm genuine short impulses.

## Data and units

* Each trace has at most 8,192 finite samples. The default minimum is two. The input contracts specify narrower bounds for individual operations. Sample magnitudes are capped at 10⁵⁰. Downstream tools may have tighter bounds.
* Sample indices are zero-based. Frequencies are Hz. Supply sampleRate between 0.000001 and 1,000,000,000 Hz. All rate-based operations assume a uniform clock. Returned detection times are seconds relative to sample zero.
* Explicit times are strictly increasing seconds in the range ±10¹². The first timestamp anchors a resampled grid. Subtract a large epoch origin before working with short intervals. The resampler rejects indistinguishable grid points.
* Keep input order aligned across paired arrays. Recordings for delay estimation and calibration must have equal sample counts. Use a common amplitude scale before dynamic time warping.
* These offline transforms can use later observations. Avoid using a reconstructed history as evidence of a real-time prediction.

## Conditioning and measurement

| Operation | Conventions and limits |
| --- | --- |
| `signal.resample` | Linear interpolation over the first through last observations, with no extrapolation. Checks every interval against maxGap in seconds. Floating-point comparisons allow a rounding interval capped at 0.01% of maxGap. The final grid point may snap to the endpoint within a rounding interval capped at 0.0001 sample. Requests must yield 2–8,192 distinct times. Interpolation alone provides no anti-alias filtering. |
| `signal.hampel` | Radius 1–64, clipped windows at edges, decisions based on the original signal. Replace a point when its absolute residual exceeds threshold × 1.4826 × local median absolute deviation. Zero deviation makes any departure from the median a candidate. |
| `signal.detrend` | Subtract the least-squares line in sample index. The slope is per sample. Multiply by sampleRate to obtain units per second. |
| `signal.savgol` | Radius 2–64 and polynomial degree 2 or 3. The full odd window must fit. Shift the window at each edge and evaluate at the requested point. Derivative orders 0, 1 and 2 give fitted amplitude, velocity and acceleration in the input units and seconds. Differentiation amplifies noise. |
| `signal.fir` | Centered Blackman-windowed sinc with odd taps from 7 through 255. Select lowpass, highpass or bandpass. Supply cutoff in Hz and upperCutoff only for bandpass. Keep edges below Nyquist. Output includes coefficients. Band and high-pass gains normalize at band center and Nyquist respectively. A low pre-normalization gain triggers a rejection. |
| `signal.notch` | Causal second-order notch with quality factor 0.1–1,000. Frequency as a fraction of sampleRate must lie between 0.000001 and 0.499999. The first observation defines a constant prehistory. Startup transients may last many cycles at high quality factors. |
| `signal.decimate` | Factor 2–16. Apply a Blackman low-pass with 24 × factor + 1 taps at 0.38 × output rate before keeping every factor-th observation. Pass the returned sampleRate to later steps. Both FIR operations reflect without repeating endpoints. Inspect filter response and edge artifacts before interpreting short traces. |
| `signal.calibrate` | Least-squares fit of reference = gain × values + offset. Returns the calibrated trace and in-sample RMSE. Constant sensor values are rejected. Validate calibration on independent measurements. |
| `signal.rms` | Trailing root mean square over 1–512 samples. Early windows use all available observations. Each window is scaled independently so a large pulse cannot contaminate subsequent windows after it leaves. |
| `signal.integrate` | Trapezoidal cumulative area for explicit timestamps, starting at zero. The absolute area splits zero-crossing segments into two triangles. Units are amplitude × seconds. |

## Detection and alignment

| Operation | Conventions and limits |
| --- | --- |
| `signal.peaks` | Exclude endpoints and plateaus touching them. Round plateau midpoints down. Prominence uses the higher of the two minima reached before a strictly taller peak or the boundary. Apply minProminence before enforcing minDistance in samples, preferring taller peaks then earlier ties. |
| `signal.crossings` | Interpolate crossing times linearly. A run exactly at the level counts once at its midpoint only if adjacent samples straddle the level. Direction is +1 rising or −1 falling. |
| `signal.events` | Start on a reading ≥ high and end on a reading ≤ low, with high strictly above low. Return exclusive end indices and maxima. A final open event ends at the array length. Filter by minSamples after segmentation. |
| `signal.delay` | Compare paired traces by Pearson correlation on the overlap at each integer lag up to maxLag, bounded by 1,024 and requiring at least half the trace and three samples. Positive means values trails reference. Ties within 10⁻¹² favor smaller absolute delays, then negative lags. Periodic traces can have ambiguous offsets. |
| `signal.match` | Slide a 3–1,024 sample reference across complete windows. Detect local maxima of Pearson correlation at or above minCorrelation, including endpoint windows. Flat windows are skipped. Equal-score plateaus use their earlier midpoint. Stronger matches suppress nearby starts within minDistance samples. Returns start indices and times. |
| `signal.warp` | Minimize squared amplitude error over a monotone path between the two endpoints, allowing horizontal, vertical and diagonal moves. The absolute index difference may never exceed radius (0–128). Returns path RMSE, visited pair count and average source index and amplitude for each reference index. Many-to-one matches can mask timing errors. |

Peak prominence uses two monotone stack passes before ranking candidates. Template matching visits at most 8,192 × 1,024 pairs per pass. Lag estimation visits at most 2,049 × 8,192 pairs per pass. Warping stores two cost rows and at most 8,192 × 257 predecessor bytes, with no dense distance matrix.

## Independent verification

From `signal_lab`, run `node tests/temporal.mjs` in a scrubbed, network-isolated environment. The tests cover all sixteen implementations, measured filter selectivity, polynomial recovery including endpoints, clipping, gap and clock failures, large and tiny values, 400 seeded peak comparisons with a walk-to-boundary oracle, and 200 exhaustive path comparisons. Maximum-size matching and warping tests exercise the advertised bounds. Each example is synthetic.
