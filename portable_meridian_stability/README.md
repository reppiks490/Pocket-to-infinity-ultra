# Meridian offline stability and magnitude

Two additive web ports of the existing owner repository T113 source: commit `2c889032576cbe7e5c26627fe9369b0c37547ad7`, `signal_lab/sensor.mjs`, Git blob `db5972f05d2bcc951367ca89e1a646c699054da0`. This is reviewed bounded source adaptation, not a new external provider, hardware connection or native MCP registration.

- `sensor.allan`: overlapping Allan deviation for uniformly sampled numeric values, powers of two block sizes and explicit sample rate.
- `sensor.triaxial`: RMS, peak and component averages from supplied aligned three-axis numeric arrays.

Limits: 2–1024 elements, finite values within ±1e6, sample rate 1e-6–1e8. Inputs are numbers only; no hardware, files, data retrieval, network, arbitrary commands, safety certification or control. The caller is responsible for compatible units and alignment.

Independent exact-rational reference controls: 407 valid synthetic samples and 16 refusal controls per Python and JS, with the same checks through registered Python, actual Worker and built offline browser. All 1,135 prior web descriptors and 842 earlier local examples preserved; staged candidate 1,137 total, 844 local, 293 public, 345 verified archive checksum entries. No public deployment or additional native registration is claimed.

Run `python verify.py /tmp/stability-fixtures.json` then `node verify.mjs /tmp/stability-fixtures.json`. Verify supplied source bytes with `sha256sum -c SHA256SUMS`.

## Independent dynamic-range precision correction

Saffron PR74 measured a cancellation boundary in the earlier prefix-difference implementation (target standalone JS blob 369bba14304d8bc855f05873cfcbda8d44cb818f). Exact reproduction: two identical 512-sample blocks with a 2^-24 perturbation at the second block start, expected deviation 8.23180634978399e-11, old observed zero. The correction uses compensated signed-sample summation and a scaled norm; Python uses math.fsum and math.hypot. The fourteen strict relative-reference cases include Saffron's nine perturbations, exact-zero control and four mixed-sign cases. They pass with relative tolerance 1e-12 and no permissive absolute tolerance; 407 prior positives and 16 refusals also pass independently in Python and JS. Reproducible: python verify_precision.py /tmp/precision-fixtures.json; node verify_precision.mjs /tmp/precision-fixtures.json. No hardware, live provider, new route or deployment claim.
