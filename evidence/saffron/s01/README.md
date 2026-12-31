# Saffron S01: closed-form maximum-size numerical controls

Base `984c723f39c75d13384b725b7fa137ade50141d9`; tested target `11d38a9568b4a4f63df75a8af23bee67620e5c3e` (merged PR #66). Target `portable_meridian_stability/stability.mjs` Git blob `369bba14304d8bc855f05873cfcbda8d44cb818f`, confirmed identical on main at the base. Target SHA-256 `388282413c425e927bfc96b2ec4b44906e7183f7d803c454ee48ae2a302460c4` matched the upstream manifest. No target changes.

Actual isolated direct JavaScript function execution, Node v24.24.0, synthetic numeric inputs only. Existing upstream verifier uses exact-rational sample controls; this independent suite emphasizes length 1024 and 1023, closed-form linear ramp invariants over every Allan block size, extreme legal sample rates, dyadic small perturbations on large offsets, and equal-norm peak tie behavior. Seven invalid input/route cases exercise rejection. No claim of native MCP, browser deployment, hardware, live data, or new executable routes. The original test harness had a unary-minus/exponent syntax error; fixed the test before the recorded run. **16/16 checks passed (9 valid cases, 7 expected refusals), exit 0.** A scratch-only negative control removing factor 2 in Allan variance denominator failed 5 ramp cases, exit 1; the incorrect copy is not included or deployed.

## Reproduce

Use the exact reviewed target source above (or verify the target hash) and copy it alongside the test in an isolated temporary directory. No packages, network, credentials, device access or installs required.

```sh
work=$(mktemp -d)
cp portable_meridian_stability/stability.mjs "$work/"
cp verification/saffron/s01/verify-s01.mjs "$work/"
(cd "$work" && sha256sum stability.mjs verify-s01.mjs && node verify-s01.mjs > result.json && sha256sum result.json)
````

Expected SHA-256 for test: `00e7621da9bdd98c53bc1569164427d7a3af063d4388e5d91de054786a453585`. Recorded JSON hash `fbea280ec0e1151459064b233f22eda74b53f6ea5784074f9245c5e7acdd11c5`; exact bytes depend on Node version reported. Read `evidence/saffron/s01/result.json` for case-level results. These are 16 test cases, not 16 new tools. No other teams' files changed.

Next: shared integration lead reviews the additive independent fixture suite; Saffron S01 checks later changes against a new unclaimed boundary rather than repeating this result. No autonomous merge.
