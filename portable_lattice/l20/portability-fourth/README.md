# L20-K — fourth-cycle direct runtime portability matrix

Final status **PASS_AFTER_HARNESS_CORRECTION**. This is a local Linux verification of 20 exact reviewed fourth-cycle Pocket Lattice source archives, distinct from L20-G's third-cycle Python matrix and L20-I's single-environment fourth-cycle acceptance. No source changes, installs, provider/brokerage access, deployment, browser/device, live-data, production, Windows/macOS or source-authenticity claims.

Eight actual cells: CPython 3.12.16 and 3.13.5 × C and C.UTF-8 × UTC and America/Chicago, with installed Node v24.24.0. Runtime probes verify selected Python (including python3 on PATH), Node, configured locale, winter/summer timezone and actual Unicode flags. Each cell runs 20 fresh exact source extractions and reviewed fixed test/CLI argv; no command text dispatched from ZIP/manifest. Archive SHA-256 and exact member inventory validated before loading; SOURCE_INDEX records pinned repo/head/path, archive/member hashes and sizes. Archive content is not included in this evidence-only ZIP; use the separately retained exact reviewed archives.

Final result: 147 unique test methods repeated across eight cells (1,176 observed methods in passing suites); 21 unique direct CLI fixture comparisons repeated (168/168 exact bytes). This is repeated execution, not 1,176 newly authored distinct methods. Separate L11-C/L17-C parity drivers internally pin child locale/timezone, so run those once per Python runtime, not eight times: 662 case executions passed, two exact receipts at Python 3.12.16 and two expected serialized receipt differences at Python 3.13.5 solely in the explicit runtime-version field. All four match after removing that field and independently checking it against the actual runtime. No claim of exact parity-driver receipt bytes across interpreter versions.

First run had relative PYTHONPATH in three direct-script packs per cell (L09-D/E10 import failures; E12's wrapped fixture integrity error). Verified actual cause via direct reproductions in SETUP_REPRODUCTION.json. Retained 24 initial affected pack receipts in matrix.json under initial_setup_failure and aggregate INITIAL_ATTEMPT_SUMMARY. Retried exactly those 24 packs with absolute fresh extraction-root PYTHONPATH, no source changes. All passed. Initial 16 suite startup failures, 16 fixture mismatches, and actual repeated attempts included in VERIFICATION.json, not hidden. Final matrix uses successful corrected evidence and preserves all earlier affected receipts. In total including setup retries, 1,216 observed method executions, 192 fixture attempts with 176 exact matches; 16 initial suite attempts ran no methods. Separate 662 parity cases are not added to test methods.

Verification from clean extracted ZIP root:
```sh
sha256sum -c portable_lattice/l20/portability-fourth/SHA256SUMS
python3 portable_lattice/l20/portability-fourth/verify_receipt.py | cmp - portable_lattice/l20/portability-fourth/VERIFICATION.json
```

Re-run corrected matrix with preinstalled identical runtime paths and exact reviewed archives in one directory:
```sh
python3 -B portable_lattice/l20/portability-fourth/run_matrix.py EXACT_ARCHIVES_DIR NEW_EXTRACT_DIR NEW_RESULTS_DIR
```
Fresh result contains timing-dependent test transcripts, expected not byte-identical to earlier receipt. The fixed original runner (run_matrix.initial.py) and narrowly gated retry_setup.py are retained for historical reproduction, not needed for corrected new runs. To reproduce retry use `retry_setup.py EXACT_ARCHIVES_DIR INITIAL_MATRIX_JSON NEW_RETRY_DIR RETRIED_MATRIX_JSON`; it retries only known setup failures and retains original per-pack receipts. No shell manifest commands. Evidence hashes and archive source pins are integrity, not an authenticity or real-system assertion.

