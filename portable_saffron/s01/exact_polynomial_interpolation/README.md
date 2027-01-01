# Exact abstract polynomial interpolation
Original Saffron standalone Newton divided differences, 2–12 unique exact rational nodes, 0–64 rational queries, sorted nodes, exact degree and coefficients in Newton basis p(x)=c0+c1(x-x0)+c2(x-x0)(x-x1)+... . Refuses extrapolation by returning null for outside queries. Node residual exact check; warning if ordinary float would collapse distinct x labels. No prediction/physical model/causal claim.
Python 3 standard library: python3 -B poly_interp.py < example.json; python3 -B -m unittest -v. Five tests passed including degree 11, 64 queries, large offset, constant and five refusals. Red baseline missing module. Independent S05 oracle and S02 rounding next; integration lead review.
db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf  poly_interp.py
e15af6d149149d03843f6cc2e5aacb17ecbd4a401467e109874e79031d2ff811  test_poly.py
16cf17fe36a0aeed3141f2ac10089f30518b50786773ff818bb96f3b03d8e6ed  example.expected.json
a52d687a6c35d85f7433dceb033038fbbb67a852caaaca4466e03425a77fb221  example.json
