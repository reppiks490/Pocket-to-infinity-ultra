# Exact interpolation display
Reviewed #819 exact node interpolator and pinned prior rounding helper. Decimal 0–18 places, half-even/half-up, signed exact display residual and user-provided nonnegative tolerance against exact interpolated value. Out-of-range query remains null, no extrapolation. This is display accuracy, not predictive or model accuracy. Python standard library: python3 -B poly_round.py <example.json; python3 -B -m unittest -v. Four methods passed, three refusals, 64 queries, negative ties, nonzero residual. Red baseline missing module. S05 independent oracle; integration lead review.
42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd  interval_round.py
db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf  poly_interp.py
6e95a102c22605d4aee54d88d2ac79af37e7b0a94ac626a5981deeccdc307c20  poly_round.py
9c407377eae40f32499e4956682da03836d4e0e08d86065d57270dcd15595905  test_poly_round.py
05be2f322b92eef5b684475bc1e587356847716c772585b59c0ef6d65ea84fc4  example.expected.json
1d08f2da24c1172885f47bc663b307676d7698f273c5ed45587e87038f0c33e8  example.json
