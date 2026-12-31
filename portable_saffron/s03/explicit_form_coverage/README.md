# Explicit form applicability coverage
Offline Python 3.12 standard-library utility. Supply fields (integer, boolean, text), each named row's explicit role for every field (required, optional, not_applicable), and literal supplied values. No rules inferred, no collection or external access. IDs ASCII bounded, max 100 rows and 32 fields. Text whitespace only is blank; integer 0 and Boolean false are valid when correctly typed. Null, missing, blank, invalid and valid remain distinct. Nonblank values on not-applicable fields are flagged even if invalid. Required denominator excludes optional/not-applicable; complete rows exclude rows with no required fields. Empty denominator returns null. Fractions are exact strings, no rounding or imputation. Unsupported scalar types, duplicate IDs/JSON keys, missing role declarations and unknown fields are refused.
 
`python3 -B form_coverage.py < example.json`
 
`python3 -B test_form_coverage.py -v`

Worked synthetic example: 2 valid of 5 required, 4 optional, 3 not applicable, one unexpected nonblank. Output preserves literal supplied value; use non-sensitive data only. Not a schema migration, survey system, automatic applicability engine, document extraction or installed Pocket invocation.
