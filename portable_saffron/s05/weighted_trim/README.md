# Exact weighted tail-trim worksheet

An original, offline descriptive companion for ordinary measurements with frequency mass. It distinguishes the original mean, lower inverse-CDF median, exact tail-trimmed mean and winsorized mean. The output shows each distinct value's original and retained weight so the effect of removing outliers is inspectable. It does **not** choose a trim level, infer missing measurements, estimate sampling confidence, or recommend a decision.

Python 3.12.16 tested; standard library only, no network or install. From this directory:

    python3 -B weighted_trim.py < example.json > result.json
    python3 -B -m unittest -v test_trim

Example: values 0, 10, 100 with weights 1, 2, 1 and one-quarter trim at each tail. The original mean is 30, trimmed and winsorized means are 10, and only weight 2 remains in the trimmed distribution. The winsorized mean keeps all original weight while clamping values to the minimum and maximum with positive retained mass. At an exact cumulative boundary, a fully removed bin is not a clamp endpoint; median instead uses the lower inverse-CDF convention.

Input: one inert UTF-8 JSON object with only trim_each_tail and observations. Each observation has value and nonnegative weight as exact bounded signed decimal or integer numerator/positive denominator strings (up to 12 digits per component); 1–64 rows; 65536 bytes. Trim must satisfy 0 <= trim < 1/2. Zero weights are excluded; duplicate values combine; no positive weight fails. Outputs are exact rational strings, not rounded floats. Exit 2 on malformed input; no output.

Tests include 48 deterministic independent integer-replication cases, known outliers, fractional cut, zero/tie/sign, permutation/weight-scale invariance, 64 rows and exact byte cap; seven explicit malformed inputs, plus cap+1 are refused. The test-first outlier assertion failed with inert stub (None values) and all nine methods passed after implementation. This is standalone source, not registered or deployed.
