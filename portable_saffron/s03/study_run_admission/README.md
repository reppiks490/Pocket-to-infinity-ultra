# Study run admission diagnostic
Before running paired measurements, identify exact caller-declared record IDs that have an absent row, missing value, explicit null, empty/whitespace value, invalid type, malformed decimal, precision loss, out-of-range number or valid decimal display representation. This is a diagnostic layer, not a new importer or a substitute for the native study contract. IDs are explicit ASCII labels; no identity inference, imputation, silent conversion, or automatic submission. Only original text values' SHA-256 and codepoint length are emitted, not raw values; hashes do not anonymize low-entropy values. Use synthetic or authorized inputs and keep private reviews private.
Two arrays, up to 500 records per side, exact IDs, optionally a value string up to 4096 characters (48 for admission). The union denominator covers both sides, eligible means both values pass displayed decimal roundtrip and range ±1e9; all_ready means 2–500 eligible IDs and no other IDs, not native readiness. Valid zero is not missing. No binary exactness or inference claimed.
Python standard library only. Run:
```
python3 -m unittest test_study_admission.py
python3 study_admission.py < example.json
```
The supplied example has five unique IDs, one eligible pair (1/5), one null, one empty, one precision-loss case and two one-sided IDs.
