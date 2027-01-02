# Dispersion capacity correction and exact reproduction toolkit
**This is a corrective companion for the previous Exact Absolute Dispersion Toolkit.** The earlier fixed 127-row XLSX partition failed on both tested 128 distinct-denominator inputs because the worksheet builder also limits total literal text to 250,000 UTF-16 units per part. Use dispersion_xlsx_budgeted.py instead for large mixed-denominator inputs. It respects both limits, preserves exact cell content, and does not modify the original generator.
The optional explicit single-copy packet reduces the tested complete receipt from 831,016 to 423,407 bytes and re-expands exactly; it does not replace the old schema. Incomplete/no-observation cases cost 65 bytes. A 512 KiB threshold is illustrative, not a verified Pocket runtime contract. Common-scale Node candidate closes the prior mixed-denominator differential gap; timing is observational only.
Python 3.12 and Node 24 tested. Original source pins and SHA-256 in SOURCE_MANIFEST.json. No external code/install, actual Office, browser, mobile, deployed or installed Pocket qualification. All inputs original synthetic abstract data.
```
python3 -B -m unittest -v
python3 -B benchmark.py
python3 -B envelope.py
python3 -B compact_check.py
python3 -B perf_oracle.py
python3 -B csv_envelope.py
python3 -B large_grid.py
python3 -B large_xlsx.py
python3 -B budget_report.py > report.html
python3 -B budget_svg.py > report.svg
python3 -B contrast.py
python3 -B compare_scale.py
python3 -B dispersion_xlsx_budgeted.py < example.json > workbook.zip
```
Historical timing receipts are not golden timing baselines. Ten deterministic replays match exact receipt bytes. The separately shipped complete-workbook.zip contains the corrected two-part synthetic max workload; no Office rendering was performed. Original project-specific source only, no separately granted third-party license claimed.
