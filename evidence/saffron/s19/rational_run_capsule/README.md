# Exact rational run toolkit
Original Saffron portable standard-library tools for supplied abstract ordered rational positions. Exact numeric equality merges equivalent spellings but preserves distinct near-equal values that binary floats may collapse. Unknown positions break observed runs; only observed adjacent pairs count as known transitions. Full statistics require all positions observed. Run fraction counts records, not bytes. No time, physical, predictive or financial interpretation.

From extracted folder (Python 3.12, optional Node for independent oracle):
- python3 -B run_length.py <run-core-example.json (or {"runs":[...]} to decode canonical numeric values)
- python3 -B sparse_run_length.py <example.json
- python3 -B run_length_csv.py <example.json >output.csv (literal typed)
- python3 -B run_length_xlsx.py <example.json >output.zip (literal workbooks, no formulas)
- python3 -B run_length_report.py <example.json >output.html
- python3 -B run_length_svg.py <example.json >output.svg
- python3 -B -m unittest -v
- python3 -B oracle.py; python3 -B grid.py; python3 -B contrast.py; python3 -B node_compare.py

Exact source and blob pins in SOURCE_MANIFEST.json; repository terms only, no independent license conclusion. No installation, Office, browser/mobile, live or deployed host proof. Clean extracted cloud scratch is not clean machine.
