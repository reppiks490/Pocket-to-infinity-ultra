# Saffron literal workbook bundle toolkit
A generic, offline literal text export: explicit rectangular JSON input with header and 1–512 data rows. Each cell is a string. The converter does not execute formulas, normalize text, infer missing cells or open external files. It measures actual UTF-16 code units, then partitions ordered rows by both the 127-data-row and 250000-unit per-workbook limits, including repeated headers. A ZIP contains static XLSX parts and a source/part hash manifest. One million source UTF-16-unit cap, 32 columns, 4096 units per cell. Workbook application behavior and installed Pocket integration have not been verified.

Run: `python3 literal_workbook_bundle.py < example.json > workbook.zip`
See `example.manifest.json` and `sample-workbook.zip`. All source pins in SOURCE_MANIFEST.json. Source from owner project with specific commit/path/blob evidence; no new redistribution license asserted. Only synthetic samples.

Verification commands (Python 3 standard library; Node required only for independent checks):
- `python3 -m unittest -v test_row_budget.py test_literal_grid_units.py test_literal_workbook_bundle.py test_budget_svg.py`
- `cd report && PYTHONPATH=.. python3 -m unittest -v test_bundle_report.py` (return to parent)
- `python3 row_budget.py < budget-example.json`
- `python3 literal_grid_units.py < grid-example.json`
- `python3 prior_grid_replay.py`
- `python3 oracle.py`
- `python3 compare.py`
- `python3 bundle_report.py < report/example.json`
- `python3 budget_svg.py < svg-example.json`
- `node contrast.mjs`

Outputs are local scratch reproducibility evidence, not clean Windows/Office/browser/mobile deployment proof. The earlier corrected dispersion-specific package remains separate. This generalizes the budget rule to explicit literal text grids. No paid calls or installations.
