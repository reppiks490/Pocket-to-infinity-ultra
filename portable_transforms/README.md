# Typed table transforms
Six fixed first-party local tools use the existing rectangular table shape:
headers are distinct nonblank literal column names (40 max), rows contain
at most 1000 records of finite bounded numeric, Boolean, text or null cells.
Missing means explicit null, not an empty string or zero. Numbers are limited
to absolute 1e12 on both input and output. Booleans and numbers remain distinct,
and integer/float representations of the same number compare equal.

- filter_conditions: exact typed equality, inclusion, numeric/text comparison,
  is_null/not_null, AND/OR. Mismatched ordered types do not match; zero-based
  source indices returned. No expressions or code.
- sort_stable: stable ordered list of up to eight keys, explicit scalar type,
  direction and null placement independent of direction.
- derive_numeric: append fixed add/subtract/multiply/divide column; null
  operand yields null; zero denominator refused or null as selected.
- group_running_sum: input-order cumulative sums by exact typed group keys.
  Empty grouping means all rows; null is a distinct grouping value.
- group_rolling_summary: trailing window of group *rows*, not elapsed time;
  minimum observed samples; sum/mean/min/max. skip omits nulls, propagate
  returns null while a null remains in the window (for running, any prior null).
- key_quality: duplicate groups only for complete keys; null key row indices
  and required-column missing counts reported separately. No person matching.

CPython standard library, no network, file or external action. Float
calculations use math.fsum and are not arbitrary precision monetary accounting.
Internal source pins, runtime bounds and explicit fixed route registry.

    python -I -B portable_transforms/native_transform.py list
    python -I -B portable_transforms/verify_transform.py
    python -I -B portable_transforms/verify_transform.py --unified
    python -I -B portable_transforms/verify_transform_transport.py
