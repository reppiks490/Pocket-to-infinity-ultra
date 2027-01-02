# Saffron literal workbook roundtrip verification toolkit
The new companion verifies two directions: explicit literal part arrays can be reconstructed against a *supplied original source digest*, and a static workbook bundle freshly generated from a known literal grid can be read back and compared with that original grid. No external or unknown archive input, file dispatcher, formula evaluation, macro or installed application access. A digest confirms equality with the supplied expected source, not identity or authority.

Run `python3 generated_roundtrip.py < example.json` to regenerate and verify the known input in memory. Run `python3 literal_reassemble.py < reassemble-example.json` to reconstruct explicit literal arrays. Limits: 512 source rows, 32 columns, 4096 UTF16 units per cell, 1M source units, <=127 data rows and 250000 units per part including repeated header; source text JSON cap 6.2M characters (repeated header representations that exceed it are refused). Exact content, no normalization. Source files and synthetic examples only; reference the owner repository and exact pins in SOURCE_MANIFEST.json. No new redistribution license asserted.

Additional local checks:
- `python3 -m unittest -v test_budget_reconcile.py test_budget_delta.py test_sparse_part_coverage.py test_literal_reassemble.py test_generated_roundtrip.py test_reconcile_report.py`
- `python3 reconcile_oracle.py`
- `python3 generated_prior_replay.py`
- `python3 budget_reconcile.py < reconcile-example.json`
- `python3 budget_delta.py < delta-input.json`
- `python3 sparse_part_coverage.py < sparse-input.json`
- `python3 reconcile_csv.py < csv-example.json`
- `python3 reconcile_report.py < delta-example.json`
- `python3 reconcile_report.py < sparse-example.json`
- `node contrast.mjs`

All checks here are local isolated standard-library Python, Node contrast, and known generated ZIP/XML readback. No native Office/browser/mobile/installed Pocket claim. The original workbook exporter from the prior toolkit is unchanged.
