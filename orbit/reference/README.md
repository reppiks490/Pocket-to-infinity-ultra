# Measurement reference data

The measurements and certified statistical values in `nist-measurements.json` were transcribed programmatically from 18 NIST Information Technology Laboratory [Statistical Reference Datasets](https://www.itl.nist.gov/div898/strd/). The [source register](nist-sources.json) records a URL, retrieval date, source byte count and SHA-256 for each file. Only numerical facts, dataset identifiers and model settings are included. The original prose, articles and site assets are excluded. These are benchmark inputs and results, with no endorsement by NIST. See [NIST terms](https://www.nist.gov/disclaimer) and individual data citations. No third-party code, executable, subscription or license to redistribute other material is included.

| Dataset | Origin credited in the NIST record | Use |
| --- | --- | --- |
| Filip | A. Filippelli, NIST | Observed degree-ten calibration |
| Wampler1–5 | R. H. Wampler, 1970 | Polynomial data with differing noise and scale |
| Gauss1–3 | B. Rust, NIST, 1996 | Two peaks on a decaying background |
| Eckerle4 | K. Eckerle, NIST | Gaussian transmittance response |
| Lanczos1–3 | C. Lanczos, 1956 | Three decay terms |
| Chwirut1 | D. Chwirut, NIST | Ultrasonic response |
| DanWood | C. Daniel and F. S. Wood, 1980 | Energy power relation |
| BoxBOD | G. E. P. Box, W. G. Hunter and J. S. Hunter, 1978 | Saturating response curve |
| Misra1a | D. Misra, NIST, 1978 | Saturating response curve |
| Thurber | R. Thurber, NIST | Cubic rational model |

The default build and tests operate offline. Revalidate a separate quarantine with `python3 -IBS scripts/import_nist.py /absolute/external/quarantine`. Only with permission for read-only HTTPS, add `--fetch` to request missing public files from the fixed NIST paths. The importer uses a system curl with user configuration disabled, no redirect, 35 KB per file and no credential input. It stops on a changed digest, an unexpected schema, a rate limit, or inconsistent reference statistics. `--write` is for reviewed source maintenance alone.

The numerical solver has no dependency on this directory. The Atlas page adds these examples as data. Solver calls receive levels, readings, weights, and the degree or family and initial parameters. The certified output is used separately for comparison only. This can be checked by examining the exported workflow. The original start is recorded in each test. Numerical methods may refine an amplitude or estimate a Gaussian starting point from observed moments before the first damped step.
