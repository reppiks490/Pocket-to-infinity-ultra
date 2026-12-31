# Unit-normalized weighted outlier worksheet
Normalize mixed ordinary measurement units before using the exact weighted trim summary. Original inputs, normalized values and the SHA-256 of both raw and normalized request are retained. Choose the dimension and output unit explicitly; temperature differences never receive absolute-temperature offsets.

Supported:
- temperature_absolute: C, F, K; absolute zero is accepted, below zero K is refused.
- temperature_difference: C, F, K; signed differences allowed and offset omitted.
- length: m, cm, mm, km, in (international inch exactly 0.0254 m); nonnegative.
- mass: kg, g, mg; nonnegative.

Exact affine arithmetic via Fraction, no silent rounding or incompatible dimensions. Input 1–64 observations, exact literal decimal/rational strings, 64KiB. Normalized value must fit the pinned weighted trim input token bounds. The result is descriptive, not a decision or forecast. Ordinary measurements only.

Run `python3 -B unit_trim.py < example.json > result.json` then `python3 -B -m unittest -v test_unit_trim`. Original example Celsius, Fahrenheit and Kelvin normalize to 0,10,100 C, weights 1,2,1; mean 30 and 25% trim/winsorized 10. Source dependency pinned to #479 SHA b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558. Six methods pass; seven invalid input examples refused. Standalone source, no registered tool, host or deployed claim.
