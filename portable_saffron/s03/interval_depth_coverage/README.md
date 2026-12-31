# Interval depth coverage worksheet

For one supplied series and a bounded half-open window, recover the exact timeline of unsampled gaps, explicitly reported nulls, known zero measurements and known positive measurements. The reviewed ledger provides exact inch/mm fractions; this companion retains that full ledger, adds chronological coverage segments, durations and exact coverage fractions. No imputation, matching, weather prediction or external data.

Python 3.12.16 standard library. Run from this directory: `python3 depth_coverage.py < example.json`, then compare with example.expected.json. `python3 -m unittest test_coverage.py` confirms mixed coverage, empty/zero, maximum 1024 rows and three refusals. The input window is limited to 31,536,000 seconds and exact source bounds. Source ledger pinned to v16 main 63c979ba2947a2a0d543e421f247fc14d03aea6b; its original merge was 548ae3ca35cdbe700f1ba2988ef953af4599d724. No installed host.
