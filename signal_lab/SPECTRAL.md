# Frequency analysis in Signal Lab

Use `dispatch` from `core.mjs` to validate the input and output and collect a local receipt. The 14 calculations in `spectral.mjs` are original JavaScript, run offline, and use no packages or downloaded data. Arrays are plain JSON. The worker can use the same source in the browser.

This example measures a 4 Hz sensor oscillation of peak amplitude 1. Its total mean-square power is 0.5. The rectangular window places all the energy at 4 Hz because the sample contains exactly four repeats.

```js
import {dispatch} from './core.mjs'

const record = {
  values: [1,0,-1,0,1,0,-1,0,1,0,-1,0,1,0,-1,0],
  sampleRate: 16,
  window: 'rectangular'
}
const {result, receipt} = await dispatch('spectrum.bands', {
  ...record, bands: [[0,3.5],[3.5,4.5],[4.5,8]]
})
console.log(result.powers, result.fractions, receipt)
```

### Choose a measurement

Each short name in this table follows `spectrum.`. Use `describe(id)` from the same module to get the exact schemas and an executable example.

| Operation | Use when | Reading the result |
| --- | --- | --- |
| `psd` | Estimate power versus frequency for one record | Multiply each density by `binWidth` to obtain power. |
| `welch` | Average a noisy spectrum over shorter segments | `frames` counts complete windows. Shorter windows trade frequency resolution for more averages. |
| `spectrogram` | Find when a component appeared | `density[timeIndex][frequencyIndex]` is a linear power density. Times mark frame midpoints. |
| `coherence` | Compare a synchronized response with an excitation | At each frequency inspect `valid`, magnitude-squared `coherence`, `gain`, then `phase`. A delayed sinusoidal response has negative phase before wrapping. |
| `bands` | Measure energy in known physical bands | Supply up to 128 increasing [low, high] Hz pairs. Overlapping bands share energy. Fractions are zero for zero power. |
| `features` | Compare spectrum shape across records | Centroid, RMS width about that centroid and rolloff are in Hz. Entropy and geometric-to-arithmetic mean flatness range from zero to one. Rolloff defaults to the first bin reaching 85% of power. |
| `peaks` | Locate dominant oscillations | Returns up to five maxima by default. Each row gives the zero-based bin, its actual density and a frequency refined by local log-parabolic interpolation where available. DC is skipped. |
| `lomb_scargle` | Sample times are uneven | Supply increasing `times` in seconds and positive minimum and maximum frequencies. `power` is the fraction of variance explained by a sinusoid with a floating offset. |
| `pitch` | Estimate repeat frequency even with overtones | Check `detected` before using `frequency`. `clarity` is one minus the normalized lag difference. |
| `cepstrum` | Locate repeat delays or echoes | Examine peaks at positive `quefrency` in seconds. The first element contains the mean log magnitude. |
| `analytic` | Measure modulation on a narrow-band sensor | Use `envelope`, Hilbert `quadrature` and wrapped `phase` per sample. `frequency[i]` measures the phase change from i to i+1 in Hz. |
| `harmonics` | Quantify distortion at a known fundamental | The joint model reports peak amplitudes, cosine phases, offset, residual RMS and total harmonic distortion. Multiply `thd` by 100 for percent. |
| `wavelet` | Compare oscillation bursts across several scales | `amplitude[frequencyIndex][timeIndex]` and `phase` use the opposite orientation from the spectrogram. Only use cells with full support, marked by `valid`. |
| `order_tracking` | Analyze a variable-speed shaft with one tachometer pulse per revolution | `orders` measures cycles per revolution. `synchronous` is one turn of averaged readings. `rpm` measures mean speed between pulses. |

### Assumptions and bounds

- Supply 8–16,384 finite readings of magnitude at most 10¹² in a consistent physical unit. Use a uniform `sampleRate` in Hz between 10⁻⁹ and 10¹², except for the irregular search. Check timestamps before dispatch. Subtract large timestamp origins if their spacing approaches machine precision.
- All phases are wrapped radians. Trigonometric fits use the convention A cos(2πft + phase). Time starts at the first sample. Trial frequencies and ranges use Hz. Results reflect the spacing of measured samples. Aliasing, drift, leakage, clipping and missing data can change the estimates.
- The periodogram, Welch average, spectrogram, coherence, bands, features, peaks and order spectrum default to subtracting the arithmetic frame mean before applying a periodic Hann window. Pass `detrend: false` to keep the offset. Other window values are `hamming`, `blackman` and `rectangular`. For a window w the two-sided density is |DFT(w x)|² / (sampleRate × Σw²). The one-sided density doubles only bins with distinct negative partners. Integrated power is the mean square weighted by w². Arbitrary lengths use Bluestein convolution to preserve the requested bin spacing.
- Bands apportion bin power by overlap with the cell around the bin center, clipped to [0, Nyquist]. Edge cells retain all bin energy. Peak detection defaults to a threshold of 0.001 times the largest density including DC. Set `relativeFloor`, `separation` in Hz and `count` up to 64 to tune selection. Use the harmonic fit for precise amplitudes.
- Frame size defaults to the lesser of 256 and the record length, or half the record length for coherence. Hop defaults to half a frame rounded down. No incomplete frames or padding are used. The limit is 60,000 frame-bin cells. Coherence needs two or more frames. Its transfer estimate is Σ(Y × conjugate(X)) / Σ|X|² for input X from `reference` and response Y from `values`. A bin is invalid when either channel has at most 10⁻²⁴ of its strongest bin power. Invalid estimates use zero. Interpret phase only with appreciable coherence. Few independent frames can give misleadingly high coherence.
- Lomb–Scargle uses 256 inclusive linear trials by default, up to 4,096 with at most four million trial-observation pairs. Singular or nearly singular sine and cosine fits have `valid=false` and zero score. The maximum score is descriptive. It supplies no false-alarm probability.
- Pitch requires at least two periods. It searches for the first local minimum of a cumulative-mean-normalized squared difference with an overlap correction and a default 0.15 threshold. Failure returns `detected=false` and zero estimates. Harmonic ambiguities remain possible.
- The cepstrum uses the natural log of unwindowed magnitude floored at 10⁻¹² of its peak. The analytic transform assumes periodic continuation. Phase near a zero envelope is unstable. The validity mask excludes amplitudes at or below 10⁻¹² of peak. Both endpoints must be valid for a frequency estimate. Missing estimates use zero.
- Harmonic regression fits 2–16 harmonics including the fundamental, default 3, using reorthogonalized QR. Each frequency must stay below Nyquist. Supply a full fundamental period or more. THD divides the root sum of squared overtones by the fundamental amplitude. Tiny fundamentals and ill-conditioned fits are rejected. Ignore phases of components near zero.
- Wavelets use a Gaussian with standard deviation `cycles × sampleRate / (2πf)` samples, truncated at four standard deviations on each side. The default `cycles` is 6. Discrete DC correction and separate quadrature gains calibrate an isolated real sinusoid at the center frequency. The 1–64 increasing frequencies must stay at or below 45% of the sampling rate. Each needs one fully supported center. Masked edge cells are zero placeholders. The automatic hop targets 30,000 cells or less. A second limit bounds the weighted sums to eight million sample visits.
- Order tracking needs three or more increasing pulse times in seconds measured from the first sample. Rotation is assumed uniform within each turn. Linear interpolation generates 8–4,096 angular samples per turn, default 32, with at most 16,384 total. Apply appropriate anti-alias filtering before downsampling. Interpolation cannot recover missing shaft detail.

### Verification

From this directory, run `node tests/spectral.mjs` in the trusted, network-isolated test environment. The tests independently evaluate direct DFT sums, all four window choices, even and odd endpoints, fitted harmonic distortion, irregular clocks, phase signs, time-frequency orientation, calibrated wavelet amplitudes and exact edge masks, rejection paths and near-limit transform lengths. They use synthetic sensor values only. No hardware, clinical or safety certification is implied.
