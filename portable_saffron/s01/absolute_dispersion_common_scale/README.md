# Exact dispersion common-scale candidate
A separate equivalent arithmetic implementation lifts the supplied rational values into one common integer scale. Baseline result schema and exact output remain unchanged. The initial exhaustive test passed a tuple rather than the required input list, correctly refused; corrected fixture now passes. Fixed local benchmark alternates reviewed baseline and candidate, three repetitions each; times vary, output digests must not. No arbitrary inputs, actual host benchmark, classification or applied prediction.
```
python3 -B -m unittest -v
python3 -B benchmark.py
```
