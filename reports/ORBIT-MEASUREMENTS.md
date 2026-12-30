# Measurement analysis with checked predictions

## Try a difficult example

Run `python3 -IBS pocket.py pilot atlas > Pocket-Atlas.html`. Open the HTML, choose **On device → Measurements**, select **NIST · Gauss3**, load it, then press **Fit and check**. The response is a pair of overlapping peaks on a decaying background. The estimated centers are about 111.64 and 147.76. Move the slider to compare an interval for the mean with the wider interval for an individual reading. The selected estimate remains visible in the downloaded report. The residual plot shows the pattern after subtracting the fitted response.

You can also paste CSV, press **Read columns** and assign level, reading and optional precision weight. Precision weights are proportional to the inverse of error variance. They are not frequencies. Keep units consistent and give each replicate its own row. Atlas supports up to 120 KB and 1,000 CSV rows. Nonlinear fits use at most 600 pairs. The local polynomial tool can take up to 1,500 pairs. Files are decoded locally and their names stay out of exported workflows. A saved workflow contains the selected measurements.

Three templates work in Atlas, CLI and MCP. See [runtime requirements](ORBIT-RUNTIME.md). Use the existing local review and explicit approval process. A plan has no side effects. The first two commands below create or inspect plans. For the last command, substitute the actual reviewed SHA-256 from the second command.

```sh
python3 -IBS pocket.py pilot plan - < examples/orbit-calibration-curve.json
python3 -IBS pocket.py pilot plan - < examples/orbit-nonlinear-response.json
python3 -IBS pocket.py pilot run - --approve HASH --request-id sample < examples/orbit-nonlinear-response.json
```

In the [unknown readings example](../examples/orbit-calibration-unknown.json), the curve is a square over [−2, 2]. A reading of −1 falls outside the measured response, zero is near a turning point and a reading of 1 has two possible inputs at −1 and 1. Selecting a unique input in the last case requires additional evidence.

## Methods and limits

The `instrument` group contains 13 calculations.

| Operation | Why use it |
| --- | --- |
| `polynomial` | Fit degree 1–12 with Chebyshev coordinates and weighted, column-scaled Householder QR with pivoting. Report coefficients in powers of the original level and preserve the stable scaled model. |
| `predict` | Evaluate response, slope and curvature from the scaled model. Extrapolation is off by default in workflows and requires explicit permission in direct calls, limited to a quarter of the original range. |
| `band` | Estimate pointwise Student t intervals for the mean and a unit-weight new observation. |
| `inverse` | Partition the measured interval at derivative roots, test endpoints and tangencies and bisect sign changes. Report all candidate inputs, ambiguity and poor sensitivity. Roots closer than numerical tolerances may merge. |
| `audit` | Check a proposed calibration against the source range and scaled normal equations. |
| `influence` | Diagnose high leverage, deleted residuals, externally studentized errors, Cook distance and PRESS. Undefined deletions stay explicit. |
| `lack_of_fit` | Decompose weighted residual error into pure error among replicates and systematic variation. Return an F tail only when estimable. |
| `level_validation` | Hold out whole input levels across polynomial orders. All replicates at a level stay together. Flag edge extrapolation and break numerical ties in favor of lower degree. |
| `robust` | Use Huber reweighting with a median absolute deviation scale. Report convergence and the weight factors so unusual observations remain inspectable. |
| `deming` | Fit a line with noise in both variables, given a response-to-level error variance ratio. Report latent levels and corrected responses. |
| `standard_addition` | Estimate native amount as intercept divided by slope. Solve the Fieller inequality for the ratio and retain disjoint or unbounded sets. Null endpoints mean open infinity in the corresponding direction. |
| `gage_rr` | Decompose balanced crossed studies into part, operator, interaction and repeatability variance. Preserve raw negative component estimates alongside the truncated estimates. |
| `bracket` | Interpolate gain and offset from paired reference checks. Do not release corrected readings beyond the verified range or across a gap exceeding the caller's limit. |

The `response` group contains seven calculations. They cover eight fixed families. Different parameter choices and family names do not count as separate operations.

- `fit` uses analytic derivatives and damped, column-scaled QR steps. Invalid trial domains and poles are rejected. For separable amplitudes, a projection or Gaussian moment estimate can improve the supplied start. The receipt identifies the method. A failed fit never gets standard errors. The composition requires convergence before publishing any result.
- `components` separates the signal contributions and gives derivatives at requested levels. `audit` checks stationarity separately with central differences, testable without the iteration history. Sign runs and Durbin–Watson statistics use row order.
- `band` returns local linearized intervals and parameter correlations. `next_levels` chooses distinct informative follow-up levels using sequential rank-one updates and the local determinant criterion. It is conditional on the fitted family and parameters.
- `profile` fixes one parameter on a finite grid and reoptimizes the others. Unresolved points remain unknown. The profile F criterion is an approximation. `compare` ranks independently confirmed families on identical observations by corrected Akaike information. Its relative scores assume the same error model. An unsuccessful candidate is visible and never treated as a successful competitor.

Intervals assume adequate model form, independent approximately normal errors and appropriate weights. These are pointwise intervals. A stationary nonlinear fit may be a local optimum. Check residuals, try multiple starting points and inspect correlations before relying on individual estimates. No user formula interpreter, uploaded code or arbitrary function callback is accepted.

## Evidence and numerical limits

The [reference data](../orbit/reference/README.md) include 18 NIST datasets with 1,321 observations. Six polynomial regressions and both supplied starts for all 12 nonlinear problems give 30 comparisons. Published answers are excluded from fitter requests. The largest absolute relative coefficient difference was 2.52 × 10⁻⁸. Deep cancellation in Lanczos1 makes its squared residual near 1.43 × 10⁻²⁵ especially sensitive to rounding. The largest relative difference in that tiny sum was 0.123% with binary64 arithmetic. Re-evaluating the returned parameter vectors at 70-digit precision reduced the maximum relative difference to 5.39 × 10⁻⁶. For exact zero reference errors the tests use absolute tolerances. The 70-digit check is a separate evaluation and does not alter the returned fit.

The numerical suite also checks 120 independently formed covariance identities, 150 explicit leave-one-out refits and 810 finite-difference derivative comparisons. The fixed exponential evaluation was checked at 4,096 points including subnormal values. The browser check compares every local example and all 30 reference fits, and replays the three exported measurement workflows. Structural and integer fields compare exactly. For these floating-point calculations the comparison accepts relative tolerance 10⁻¹¹ or absolute tolerance 10⁻¹².

```sh
node --disable-proto=throw --disallow-code-generation-from-strings tests/lab_science.mjs
python3 -IBS tests/check_precision.py
python3 -IB tests/check_device.py
```

See the [numerical receipt](receipts/t318-science.json), [70-digit replay](receipts/t318-precision.json), [device checks](receipts/t318-browser-science.json) and [MCP replay](receipts/t318-mcp-science.json). The 20 new operations bring the offline Orbit catalog from 282 to 302 IDs, including one existing composed study. With the W08 fixture there are 1,391 IDs after four exact overlaps. The reference files, 30 comparisons, three templates, parameter families, UI, MCP entry points and repeated trials each add zero to the calculation count.
