# Numerical reference checks

The optional Python suite exercises each Signal Lab ID through the Node CLI. It compares representative outputs to independent calculations in NumPy, SciPy and small mathematical fixtures. The CLI, MCP and browser calculations have no Python package dependencies.

## Reproduce

Use a trusted machine with Node and an existing scientific Python environment. The verified test environment used Python 3.12.14, NumPy 2.3.5 and SciPy 1.17.0. Those packages are only used by this test. No package code, binaries or datasets are included. NumPy and SciPy are BSD-licensed projects with separate notices for the libraries they distribute.

From `signal_lab/` on Linux with unprivileged user and network namespaces available, run the following command. Use a PATH restricted to the intended system and runtime directories.

```sh
env -i PATH="$PATH" LANG=C.UTF-8 unshare --user --map-root-user --net python3 -I -B tests/reference.py
```

Each calculation launches a new process with a restricted environment, passes synthetic JSON through stdin and checks the tool ID in the returned receipt. The test checks the CLI inventory against the exact set of IDs with comparisons. A missing reference package means this optional suite is unavailable. The built-in JavaScript tests remain independent.

## Evidence and interpretation

The synthetic experiment uses seed 113, a 128 Hz sample rate, a 509-point noisy periodic trace, a delayed noisy response and a jittered clock. Separate fixtures cover a repeated waveform, impulsive changes, speed variation and nested load cycles. No recorded sensor data is required.

| Family | Checks |
| --- | --- |
| Sensor | Quoted CSV, jitter, quantiles, dynamic vector magnitude, Allan deviation from sliding block means, hand-counted closed and residual load ranges, signed power from spline roots, clipping runs and CUSUM via suffix sums |
| Time | Interpolation, rolling RMS, trapezoids, trend and calibration fits, derivatives at edges and interior, filter responses and decimation, event timing, spike repair, matched windows and lag estimation |
| Alignment | An asymmetric 37 by 42 grid is solved as a constrained shortest path with SciPy Dijkstra. Path cost, length and the mean source index per target are compared. |
| Frequency | Periodograms on even and odd lengths, Welch, spectrogram, coherence and complex transfer, peaked bins, spectral features, frequency bands, pitch, cepstrum, Hilbert, irregular Lomb–Scargle, harmonic regression and speed-normalized rotation orders |
| Wavelet | Gaussian-weighted local least squares independently fits a constant, cosine and sine. Amplitude, phase and full-support masks are checked at three scales. |
| Report | CSV through clock, levels, periodogram, strongest bin and frame-by-frame spectrogram |

The run checked **40 IDs** including the report, **44 CLI calculations** and **14,048 finite scalar comparisons**. The CLI inventory query is excluded from the calculation count. Repeated calls and the composed report add no new kernel counts. Integer and boolean reference arrays require exact equality. Floating-point and complex results use absolute tolerance 2×10⁻¹⁰ plus relative tolerance 10⁻⁸ times the reference magnitude. Spectrogram centers differ from SciPy's frame-edge convention by half a sample. The notch quality factor is converted to SciPy's digital half-power bandwidth convention.

The suite covers selected fields and inputs. It does not certify hardware measurements, every boundary condition or the reliability of a downstream decision. For explicit refusal and extreme-size cases, run the JavaScript suites.

Meridian owns reruns after integration. Any discrepancy should be investigated against the same input and reference versions before adjusting tolerances.
