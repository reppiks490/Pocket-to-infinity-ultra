# S01 independent high-dynamic-range experiment

Base and tested commit `984c723f39c75d13384b725b7fa137ade50141d9`, source `portable_meridian_stability/stability.mjs`, blob 369bba14304d8bc855f05873cfcbda8d44cb818f; source SHA-256 388282413c425e927bfc96b2ec4b44906e7183f7d803c454ee48ae2a302460c4. Node v24.24.0 direct isolated invocation. Separate from PR70 (which tested ramps, constants, boundaries and refusals). No production changes.

Two identical 512-sample blocks (one zero followed by 511 samples of 1e6), then add exact dyadic perturbation p to the first sample of block 2. Only one pair exists at m=512; expected overlapping Allan deviation is p/(512 sqrt(2)). Independently compute paired differences before compensated summation; this retained the exact analytical value in all nine nonzero cases. Zero-perturbation control returned zero. Wrong normalizer (omitting sqrt(2)) fails the analytical comparison.

**Observed precision limitation**: five larger perturbations retained the expected positive deviation; four tiny positive perturbations (p=2^-24 through 2^-28, sampled exponents in result) rounded to zero with the original prefix-sum implementation. Worst relative error 100%, worst absolute error 8.23180634978399e-11. All cases are within the existing Python reference absolute tolerance 1e-10; this is not proof of a contract violation or failure of all cases. No hardware or real signal performance claim. The independent calculation is a narrow reference for this fixture, not a full production replacement or approved algorithm change.

Reproduce with exact source as sibling of test (isolated scratch):
```sh
work=$(mktemp -d)
cp portable_meridian_stability/stability.mjs "$work/"
cp verification/saffron/s01/dynamic-range.mjs "$work/"
(cd "$work" && sha256sum stability.mjs dynamic-range.mjs && node dynamic-range.mjs > result.json && sha256sum result.json)
```

10 cases: 9 measured positive perturbation comparisons, one zero control. Experiment exit 0 checks reference and controls, not blanket target PASS. Test SHA-256 de4cee6b1ed5f3cc9e9111322048c89f98d4e3ac743edbb504b49770ef0f0fac. Result SHA-256 02b82674da519d1eb42bfeb19fd628c68deb11cb10c1866b7b077a819734688e. See evidence/saffron/s01/dynamic-range-result.json. No external data, packages, network, credentials, runtime registration or deployment.

Next owner shared integration lead: review whether the supported precision contract needs a nonzero-retention qualifier at high dynamic range; consider independent S18 cross-host comparison before any algorithm change. No existing owner implementation modified. S01 next examine new boundaries rather than rerun this exact fixture.
