# L09-D — Variable declared capacity accounting

Synthetic offline input only. Supply one JSON object with an integer half-open window, weighted demand intervals as in L09-B, and schedule [{start,end,capacity}]. Schedule spans must be positive, within the caller window, and disjoint; touching is permitted. Missing schedule is unknown, not zero. Demand clips as in L09-B; zero-weight intervals retain active counts. All endpoints signed 32-bit, weights and capacities nonnegative 31-bit, at most 2,000 each, CLI input 1 MiB and output 16 MiB. Integer unit-times serialize as decimal strings, never floating-point. Known capacity balances known demand + unused = declared budget + overload; unknown demand is separately counted, with unknown capacity/overload/spare null. Idle and empty are orthogonal to known status. No extrapolation or completeness, actual resource measurement, optimization, dispatch, provider or inference.

From extracted root:
```
PYTHONPATH=. python -B portable_lattice/l09/variable-capacity/variable.py < portable_lattice/l09/variable-capacity/example.json
PYTHONPATH=. python -B portable_lattice/l09/variable-capacity/test_variable.py
```
Fixed dependency L09-B remote-readback archive SHA a8d575da1f8449d69ce5058d356ef1dc17929af3cfb8f996abb89d5985468763. Base main a95d82db1019157b0c17f49c13caba6b03be8b21; PR #125 parent becc715d3ab182d3a4edf007f5b0f0e3e7d0092d. Exact 150 brute integer-time cases, 80 constant-capacity pinned comparator cases, 14 invalid CLI envelopes, huge integer and zero window cases, actual sample CLI. Hashes identify bytes, not authenticity or privacy.
