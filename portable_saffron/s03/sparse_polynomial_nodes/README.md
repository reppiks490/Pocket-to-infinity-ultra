# Sparse abstract interpolation coverage
Original Saffron #819 exact interpolator, sparse x/y state absent/null/blank/invalid/observed (true zero retained), declared denominator and complete fraction. Duplicate observed x refuses both subset and full, even when y missing. At least 2 valid nodes needed. Known-subset polynomial is a separate construction, not reconstruction of missing nodes, and full result is null unless all complete. Query outside known range remains null. No forecasting or real-world inference.
Python 3 standard library: python3 -B poly_coverage.py <example.json; python3 -B -m unittest -v. Four methods passed, three schema/bound refusals, duplicate state; exact example replay. Integration lead review; S05 independent controls and S08 literal ledger.
90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b  poly_coverage.py
db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf  poly_interp.py
c4bbbb22f9799e682ffd9b4eea9c0c56a238a8b00398a7671769f8d39776fd42  test_coverage.py
abd09dc317a40fab608474fed1e74c1182342e3fa885cd4b8d13bb01f3237d03  example.expected.json
33cd12d228420aaa3dd3ffaa9573b7d6de4d47fa5220619bb06be93e39312633  example.json
