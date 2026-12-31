# Saffron S01 — exact squared-norm diagnostic

Compare naive sqrt(sum(float squares)) with the standard Python stable hypot path. Reference is the exact **squared** norm of supplied decimal scientific strings, not a rounded square-root oracle. Relative squared error uses exact rational arithmetic on the represented returned float squared; the caller supplies explicit nonnegative tolerance. This diagnoses overflow/underflow and precision boundaries, not real-world measurement accuracy. Nonfinite result represented as null and no tolerance pass; zero reference accepts only exact zero.

```sh
python3 norm_diagnostic.py < example.json
python3 -m unittest -v test_norm.py
```

Example 1e200 and 1e200: naive squaring produces nonfinite, stable hypot yields finite and meets 1e-12 relative squared tolerance. Also tested 1e-200, naive zero but stable hypot within tolerance. Input 1–32 decimal strings, up to 18 whole and 12 fractional digits, optional exponent ±300, max 32768 bytes. Conversion exceeding finite float refused. No nonfinite JSON values or external packages. Sign of zero is irrelevant to norm and not represented. This is not a physics/engineering safety certification.

Python 3.12.16: eight actual CLI subprocess tests after initial missing script red: exact 3-4-5, overflow, underflow, zero, sign permutation, invalid values and tolerance, row limits, and exact zero-tolerance sensitivity. No native host or whole-project test.
