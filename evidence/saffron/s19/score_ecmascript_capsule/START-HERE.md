# Saffron cross-runtime synthetic score toolkit

This original reviewed source is a portable synthetic diagnostic, not an official gradebook. No installs beyond existing Python 3.12 and Node 24 with WebCrypto were used. Open example.html as a passive report; example.csv provides the typed grid. Both represent the same synthetic coverage input. Read SOURCE_PINS.json for precise repository source provenance and SHA256SUMS for extracted member integrity. Redistribution is limited to these owner-authorized original source and synthetic fixtures; no third-party runtime or private archive included.

Run from the extracted directory:
- node --test threshold/test_score_round.mjs test_score_coverage.mjs test_score_csv.mjs test_report.mjs
- python3 compare.py
- python3 verify_grid.py
- python3 verify_unicode.py
- python3 verify_workbook.py
- python3 inspect_report.py
- node generate.mjs > report.html

The Node modules use a parsed safe integer subset; raw JSON parser parity, floating lexemes, actual browser rendering, actual Office and installed Pocket are not verified. Digests identify content rather than authenticity. Read the named result JSONs for exact proof and limitations.
