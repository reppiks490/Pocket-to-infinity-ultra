# Candidate: three bounded direct local adapters

This candidate removes the fixed child-process hops from Saffron's reviewed standalone capacity worksheet, rational influence and roundtrip coverage CSV. The functions accept literal bytes, not paths, commands, providers or generic tool selectors. They are not registered in Pocket yet. The gateway must verify source hashes before importing; keep its existing outer 1 MiB envelope. For CSV/coverage, use a maximum 524,288-byte inner literal JSON envelope, and explicitly return only validated compact results. Standalone limits may be wider; preserve that distinction.

- capacity_worksheet: assignment-days, daily active-ID histogram, exact coverage and average counts. Not workday staffing/resource capacity or source authentication.
- rational_influence: decimal or explicit integer fraction strings, exact weighted mean and leave-one-out values. Uses bounded integer scaling and refuses excess precision.
- coverage_roundtrip_csv: fixed validated civil coverage receipt -> inert CSV -> exact typed inverse. Refuses CSV exceeding 262144 bytes before returning it.

Four dependency files are exact copies of reviewed source. Two are already fixed in native v12 (the compact and weighted sources); the later integration must reuse exact native copies, not duplicate modules. CSV exporter/inverse are pinned project-owned source from Saffron #437. Original reference directories for verification must be materialized from exact pins:
- Capacity #457, 35854ccb91b52f17de057d15e2d43975b4a7aab9, portable_saffron/s12/capacity_worksheet
- Rational #436, c3b97901130e251f37e6b145f0eac080a11393c5, portable_saffron/s05/rational_influence
- Roundtrip CSV #437, 169f3338f1ac5a9965ef81076cc6bb799591fd3a, portable_saffron/s08/roundtrip_coverage_csv

Verification: run Python from this folder with `python -B verify_direct_adapters.py <exact-capacity-dir> <exact-rational-dir> <exact-csv-dir>`. The test harness executes only these fixed, blob-pinned reference scripts; candidate runtime itself does not spawn commands. Source reference unit tests passed 6+9+5, exact direct comparison cases 32+32+33 and 11 matched refusals. This is candidate-source proof only, independent review and actual gateway transport acceptance remain necessary. Live site remains unchanged.
