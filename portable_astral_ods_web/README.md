# Literal typed ODS interchange

First-party T216 `doc.ods_create` source: `cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4:pocket_forward/execution-bridge/lab_files.py` blob `143ccfb060b6113aca5b33e9cc5b2be93e09db0e`.

Generic typed literal spreadsheet, not the separate Astra Study workbook workflow. Caps: 24 unique nonblank headers, 128 rows, 1024 cells including headers, 8,000 total text characters, 85,000 bytes. Finite numbers within ±1e9 exactly round-trippable to six decimal places; Boolean, string, and null distinguished. Formula-looking values remain literal strings, no formula fields or external links, no macros, no arbitrary input archive or caller path. ZIP_STORE fixed names and timestamp for exact Python/JS bytes. XML-level literal whitespace reconstruction; no LibreOffice GUI certification.

Run `python verify.py /tmp/ods-cases.json && node verify.mjs /tmp/ods-cases.json`. 404 distinct positive ZIP CRC, manifest, typed XML readbacks and 19 refusals; actual registered Python, Worker and built browser parity separately verified. No additional native or provider count.
