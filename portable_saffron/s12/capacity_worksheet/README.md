# Exact coverage capacity worksheet

A directly runnable, offline Python 3.10+ companion for the specific Saffron civil-date coverage receipt. With the two exact source files in one folder:

    python3 capacity_worksheet.py < example.json > result.json
    python3 -m unittest -v test_capacity.py

It reports union coverage, overlap, uncovered days, assignment-days (active ID count × segment days), exact rational coverage and activity averages, peak simultaneous active IDs, histogram and per-ID days. The covered-only average is null when coverage is zero. Every valid result is tied to the exact receipt SHA-256, and the receipt's original source digest is a caller-supplied label, not authentication. The example is a four-day overlap: four assignment-days, three covered, one overlap, average all days 1, average covered days 4/3.

The bundled compact_coverage.py is the exact corrected original Saffron source adopted in v12, blob cae5c91322cc5b1e3ed52238384cb7dfb33bfb5f, SHA-256 52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a. Its fixed filename and digest are checked before the local call. Input ≤1 MiB, compact receipt ≤262144 bytes, 3660 civil days,64 IDs,129 segments. Only specific validated receipts; no arbitrary formula execution, spreadsheet app, network, files outside the fixed dependency, live data or installed host. Civil-date counts are not workdays, hours or resource capacity constraints.

Composition: use the reviewed Saffron date producer at 4621cbe6a8ea23f735aaae3d8e8162be40285c66 and S08 roundtrip CSV package #437 at 169f3338f1ac5a9965ef81076cc6bb799591fd3a. Run the included verify_composition.py with directories for the date source, wrapper/inverse, and this folder. The fixed 64 overlapping spans result in 4096 assignment-days,127 covered,125 overlap, peak64, exact daily independent arithmetic and exact restored receipt bytes. Tested on Python 3.12.16; six dedicated CLI tests (red before implementation, green afterward), identical example and composition replay, altered compactor hash refused in scratch, no generic runtime or full project test run. Original safe source; repository integration lead retains approval.
