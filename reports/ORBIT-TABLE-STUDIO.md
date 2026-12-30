# Pocket Atlas · local CSV analysis studio

## What changed

The mobile Atlas now accepts a bounded CSV directly from the device and
builds a six-step Pocket workflow over that data: filter out rows with a
missing chosen field, stably sort, derive a numeric value, calculate grouped
running and rolling summaries, then audit keys and required fields. The operator selects
column types and fields; the browser does not infer that an ID such as `0012`
is a number. The workflow contains ordinary JSON for the user to inspect and
save. Pocket performs the actual computations after its plan is reviewed and
approved.

CSV handling is local to the page. It does not include the source filename in
workflow JSON and sends no request. Blank cells become explicit nulls. Every
column starts as text; a user may explicitly choose number or Boolean.
Numbers must be finite, within 1e12 and safe when represented as integers.
The generated arithmetic is selected from add, subtract, multiply or divide;
divide-by-zero is represented as null and surfaced by the transform result.
No expressions, formulas, code, dependencies, external providers or file
access are added to Pocket.

Limits are 120 KB per CSV, 1,000 data rows, 40 distinct nonblank headers,
400 characters per cell, and the existing 500 KB workflow envelope. Quoted
commas and escaped quotes are supported. A malformed quote, ragged row,
duplicate header, oversized value, bad explicit conversion, or missing
numeric column refuses workflow construction. This is a plain CSV reader;
it does not open spreadsheet workbooks or interpret spreadsheet formulas.

## Use

```sh
python3 -IBS pocket.py pilot atlas > Pocket-Atlas.html
```

Open the page, choose a CSV in **Local data studio**, assign its column types,
choose the filter, sort, numeric inputs, optional grouping and key, then build
the six-step workflow. Inspect the JSON before saving it. From the Pocket
source directory:

```sh
python3 -IBS pocket.py pilot plan - < workflow.json
# Review the plan digest, then run only that plan:
python3 -IBS pocket.py pilot run - --approve REVIEWED_SHA256 < workflow.json
```

The browser drafts JSON; the local Pocket worker runs the selected fixed
operations. The example workflow and reusable recipe remain available at
[`orbit-transform.json`](../examples/orbit-transform.json) and
[`typed_table_review`](ORBIT-TRANSFORMS.md).

## Verification

The Chromium mobile-viewport check uses an existing browser at 390×844 CSS
pixels / 3× scale. It loads a synthetic six-row CSV, selects numeric fields,
builds the six typed routes, executes them through Pocket's local runner, and
checks the zero denominator and missing-value quality report. It also checks
that the source filename is absent, malformed quoted CSV and invalid numeric
conversion are refused, exactly 40 columns are accepted and 41 are rejected,
PNG quickstarts and checked downloads still work, and there are no external
requests or browser errors. See
[`atlas-image.json`](receipts/atlas-image.json). This is a headless viewport
check, not a physical handset.

The Atlas change adds zero worker operations or route IDs. It makes the six
existing typed table operations directly usable from a local file in the
mobile workflow. Current counts are 226 native operations, 264 Orbit IDs
including one study, and 1,353 IDs when the optional W08 local package is
included under the recorded four-name overlap rule. The mobile receipt also
replays the text-inspection and abstract-diagram audit quickstarts.

## Files

`orbit/atlas.html`, `orbit/catalog.py`, `tests/verify_atlas_mobile.py`,
`reports/ORBIT-TABLE-STUDIO.md` and `reports/receipts/atlas-image.json`.
The updated Atlas SHA-256 is pinned in `orbit/catalog.py`; the Pocket worker
pins are unchanged.
