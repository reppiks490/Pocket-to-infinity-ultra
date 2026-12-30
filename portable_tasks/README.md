# Pocket: three complete local tasks

This demonstrates **20 distinct existing routes** on one initialized local MCP
connection. It is a fixed, reproducible example client, not a general autonomous
workflow runner. It does not add routes to the verified local tool inventory, measure
an AI model's reasoning, or activate a connector in an unsupported host.

1. **Inventory:** JSONL file creation and readback -> exact minimum-cost stock
   purchase -> forecast error -> editable chart workbook -> workbook readback,
   CSV and independent PDF text readback.
2. **Research:** recover standard errors from synthetic intervals -> pool
   effects and estimated heterogeneity -> forest chart -> Word and ODT reports,
   with independent DOCX and MCP ODT content readback.
3. **Artwork:** build editable curve, measure and sample it -> render two original
   line artworks -> verify PNG and exact changed-pixel counts independently.

Every task uses synthetic data and checks analytical expected results. Artifact
bytes are verified against the producing tool's reported digest. The client also
proves malformed/infeasible operations refuse, documents actual composition limits
(the original DOCX output is larger than the small DOCX reader limit; the renderer
can produce a 640px-wide PNG beyond the 512px audit limit), and verifies that a
separate local session without Node refuses the missing runtime yet can still
create a JSONL file. ODT object heading order is canonical, not insertion order.

From the root of an authorized checkout, with Python 3.12, Node 22+, and the
existing document, raster, and PDF dependencies described in portable_unified:

```sh
python -I -B portable_tasks/verify_tasks.py --export
```

This creates **a new** `pocket-task-results/` directory containing eleven
actual verified example files and a JSON receipt; it refuses an existing
directory. Omit `--export` for a receipt only. For verification on the
reference-compatible rendering host:

```sh
python -I -B portable_tasks/verify_tasks.py | python -I -B portable_tasks/compare_receipts.py
```

The frozen example receipt records 166 tools; fresh runs verify the current manifest and preserve all original task controls.
Office/PDF file metadata may vary between runs; semantic validation is repeated
on each artifact, rather than pretending byte-identical regeneration. Raster
counts also depend on renderer versions.

The checked-in `EXAMPLE_ARTIFACTS.json` holds the eleven synthetic artifact
bytes encoded as base64 (because the source delivery API is text-based).
`EXAMPLE_RECEIPT.json` is the actual corresponding run with file hashes. To
materialize those exact committed files without any tool runtime:

```sh
python -I -B portable_tasks/materialize_examples.py
```

This validates every hash before writing into a new
`pocket-committed-examples/` directory. No provider calls, downloads, no
installation, no user data, no live trading or external action.

The extractor also has independent readback, existing-directory, changed-byte,
and unexpected-name controls: `python -I -B portable_tasks/verify_example_materializer.py`.
