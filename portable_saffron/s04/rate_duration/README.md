# Saffron S04 — exact rate-duration reconciliation

Integrate ordinary supplied piecewise-constant signed rates over successive positive durations. Exact unit factors normalize to metres, litres or item-equivalents per second, with exact rational quantities and time-weighted mean. Supported rate units m/s, cm/s, km/h, L/min, mL/s, items/s, items/min and items/h; durations s/min/h. Mixed dimensions or unrecognized labels refused, no ambiguous aliases, no affine temperature conversion. Signed rates mean net change (not physical distance traveled); item-equivalents may be fractional, not allocation of indivisible stock. No hazardous, regulated, or live data use.

```sh
python3 rate_duration.py < example.json
python3 -m unittest -v test_rate.py
```

Sample 36 km/h for 30 minutes and 5 m/s for 60 seconds yields 18,300 m net over 1,860 seconds, mean 305/31 m/s. Exact decimal strings up to 18 whole and 12 fractional digits, no exponent notation. 1–64 segments, max 65,536 input bytes, no overlapping timestamps or calendars. Exit 2 on invalid input. Standard library only.

Python 3.12.16: eight actual CLI subprocess tests after missing-script red, normal distance/volume, signed cancellation, split-unit invariance, mixed dimensions, zero duration, invalid unit and tiny exact quantity. Not native Pocket invocation, deployment or measurement safety validation.
