# Saffron S06 — date-only project coverage

Identify covered dates, overlaps, uncovered gaps and the exact span IDs active in each contiguous segment of an abstract project horizon. Intervals use inclusive start and exclusive end, clipped to the given horizon. Date arithmetic is Gregorian civil days; touching intervals are not overlaps. Spans can represent staffing coverage, project stages or other ordinary supplied date intervals, not availability or authorization to schedule. No time zones, holidays, personal calendars or elapsed-time calculation. This complements shared workday calendar intersection rather than replacing it.

```sh
python3 coverage.py < example.json
python3 -m unittest -v test_coverage.py
```

The leap-year example covers Feb 27–Mar 4, with four covered days, one overlap day and two uncovered days. The horizon is 1–3660 days, up to 64 unique nonempty span IDs, dates exactly YYYY-MM-DD and positive half-open spans. Empty span list returns uncovered horizon. Segments use sorted IDs and deterministic ordering. Exit 2 on invalid envelope or date. Input byte cap 65,536. Only standard library.

Python3.12.16 eight actual CLI subprocess tests passed after initial missing-script red, covering leap overlap, exact touching, clipping/disjoint, permutation invariance, 1900/2000 boundary, invalid dates/ranges, duplicate ID and horizon limit. No live personal scheduling, native Pocket invocation, or full project test.
