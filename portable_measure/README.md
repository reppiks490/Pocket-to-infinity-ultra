# Exact bounded measurement and quality arithmetic

Six first-party local data-only functions. Input numbers are explicit bounded
decimal strings, not floats. Unit names are literal and fixed: length, area,
volume, mass, time, absolute temperature, and temperature differences. Exact
results include reduced rational numerator/denominator strings and explicitly
rounded (half-even) decimal display. Rounding never determines interval class.

- measure.convert: exact compatible unit conversion, including separate
  absolute Fahrenheit/Celsius/Kelvin and delta units; reject below absolute
  zero, incompatible dimensions, unknown units and malformed numbers.
- measure.summarize: normalize compatible units then count, preserve missing
  and exact sum/mean/min/max; absolute temperature sums refused as null,
  all-missing aggregates null.
- measure.independent_sum: additive independent standard uncertainties via
  root-sum-square. Exact variance; root displayed with exact integer midpoint
  rounding. Exact root ratio given when rational; otherwise null. Does not
  handle correlated observations, calibration or safety assessment.
- measure.significant_round: given explicit significant-digit target, emit
  decimal and scientific display with half-even rounding and carrying.
  Does not infer input precision or uncertainty.
- measure.tolerance_check: classify supplied symmetric interval versus closed
  caller thresholds, with exact comparisons and explicit partial overlap.
  Descriptive only, no compliance, safety, medical, or engineering approval.
- measure.scale_drawing: simple exact length scale for ordinary drawings,
  given positive integer drawing/actual ratio. No design advice or safety
  certification.

Python 3.12 standard library only. No file writes, executable expressions,
network access, installations or provider calls. Unit constants derive from
fixed definitions; exact conversions are not proof of measurement precision.

    python -I -B portable_measure/native_measure.py list
    python -I -B portable_measure/verify_measure.py
    python -I -B portable_measure/verify_measure.py --unified
    python -I -B portable_measure/verify_measure_transport.py

The combined synthetic paper-strip task generates editable Excel tables and
a native Excel chart through the existing fixed tools; openpyxl independently
reads exact rows and chart data.
