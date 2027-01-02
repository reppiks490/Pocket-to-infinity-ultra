# Signal Lab coverage

Each row passed a direct example, a repeat with reordered fields, a real local MCP stdio call, an extra-field refusal, schema checks and an offline Chromium worker run. The reference column counts finite scalar comparisons in a separate synthetic Python suite. It is not a count of capabilities. See examples.json for full input and result digests.

| Tool | Type | Calculation | Reference values | Example SHA-256 prefix |
| --- | --- | --- | ---: | --- |
| sensor.read | operation | Read sensor CSV | 509 | f74255a48fa72975 |
| sensor.clock | operation | Check sample timing | 3 | 6761af0f2d474844 |
| sensor.levels | operation | Measure vibration and signal levels | 7 | ceeee46d24fe77b9 |
| sensor.allan | operation | Measure stability over averaging times | 8 | 152b94f9b3636668 |
| sensor.rainflow | operation | Count load cycles | 15 | e9dc36912e6b57f6 |
| sensor.energy | operation | Integrate signed power | 3 | 99cd3d4878bb3a7b |
| sensor.triaxial | operation | Combine three synchronized axes | 510 | 3febc4f49a4513ca |
| sensor.clipping | operation | Find saturation runs | 120 | f6f87207e1bbdd6f |
| sensor.cusum | operation | Detect persistent shifts | 122 | afd710b5474e84e8 |
| signal.hampel | operation | Hampel spike repair | 520 | 6492db2d6253af97 |
| signal.detrend | operation | Remove linear baseline | 509 | 7df248d124ec2de6 |
| signal.resample | operation | Regularize irregular sampling | 1018 | 6d354b9039ff6e7e |
| signal.peaks | operation | Find prominent peaks | 86 | 55aa8c693343ff8a |
| signal.savgol | operation | Savitzky–Golay smoothing and derivatives | 1527 | 260e4fa0900603e6 |
| signal.fir | operation | Zero-phase FIR filtering | 570 | e5a57133f929b1e2 |
| signal.notch | operation | Reject a narrow interference tone | 509 | adccf1be2c02135f |
| signal.decimate | operation | Anti-aliased rate reduction | 129 | 63335412ea5fdb97 |
| signal.events | operation | Hysteresis event intervals | 60 | bda5b85532bff93a |
| signal.delay | operation | Estimate inter-sensor lag | 2 | 372b220a62b8e96e |
| signal.rms | operation | Rolling RMS envelope | 509 | 5d98f15210ab11c0 |
| signal.crossings | operation | Interpolate level crossings | 60 | e3d2107e6706a4d5 |
| signal.integrate | operation | Integrate irregular samples | 510 | 0102aa80b964257b |
| signal.calibrate | operation | Calibrate a linear sensor | 511 | ec2f11844068717d |
| signal.match | operation | Detect a waveform template | 56 | 0afb1d1ac367727b |
| signal.warp | operation | Dynamic time warping | 44 | 28c81c14f6fc6540 |
| spectrum.psd | operation | Measure power spectral density | 1281 | 8e08ac4248535a72 |
| spectrum.welch | operation | Average power spectra over time | 96 | af06dc62e1c7b479 |
| spectrum.spectrogram | operation | Locate changing frequencies in time | 832 | c48fd2f316e1a182 |
| spectrum.coherence | operation | Compare synchronized input and response | 144 | ee97f2e416d903c5 |
| spectrum.bands | operation | Integrate power in frequency bands | 2 | 97eb5d603b836b35 |
| spectrum.features | operation | Describe spectral shape | 3 | beeb98d036347270 |
| spectrum.peaks | operation | Find dominant frequencies | 2 | 7acd5301b8619fae |
| spectrum.lomb_scargle | operation | Search periods in irregular observations | 258 | 2c572cfe968697d6 |
| spectrum.pitch | operation | Estimate a repeating cycle | 1 | bb4bb119beedf828 |
| spectrum.cepstrum | operation | Detect echoes with the real cepstrum | 255 | 2a8c6d21f77158b7 |
| spectrum.analytic | operation | Extract envelope and instantaneous frequency | 1526 | 683b37edaaf33f4b |
| spectrum.harmonics | operation | Fit harmonics and measure distortion | 9 | 19abdb4184e5dae0 |
| spectrum.wavelet | operation | Localize transient oscillations | 379 | 5308a4f92cf4eae1 |
| spectrum.order_tracking | operation | Track vibrations through speed changes | 161 | 23dc0d37b179ac8d |
| lab.report | workflow | Analyze a recording | 1182 | 30596227f3acb4b8 |

## Controlled task comparison

Each task had twelve known-answer cases. Both methods received the same measurements, with no provider calls. All 36 runs per method returned outputs. No paid tools or model inference were used. Accuracy means the result was within the fixed tolerance in tests/benchmark.mjs.

| Task | Simple method | Simple correct | Pocket method | Pocket correct |
| --- | --- | ---: | --- | ---: |
| Estimate a tone | Uniform-clock Fourier search | 3/12 | Floating-mean Lomb–Scargle | 12/12 |
| Identify inter-channel delay | Difference between maximum indices | 4/12 | Bounded lag correlation | 12/12 |
| Calculate delivered energy | Clip negative endpoints before trapezoid | 3/12 | Split linear ramps at zero | 12/12 |

On this run the simple methods took 41.182 ms and the validated Pocket dispatches with receipts took 213.802 ms. Both finished all tasks. Incorrect results totaled 26 and 0, respectively. These fixtures target uneven sampling, isolated transients and sign changes. They include regular controls and do not represent a random workload, a model benchmark or guaranteed field performance. Timings vary with runtime and hardware. See benchmark.json for individual outputs.
