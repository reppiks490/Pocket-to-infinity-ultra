# Material coverage report
Static HTML from exact material planning coverage. Four metrics, complete/incomplete/no declared materials state, 500 maximum detail rows with required, observed unit and literal stock, known pack count and remaining. Known packs cover only explicitly valid stock items; unknown values are not zero, mismatched units not converted, no pooling distinct materials. All user text escaped and JSON-prefixed. Labeled focusable scroll area, plain-text status, no script or remote resource.

`python3 -B render_material.py < example.json > report.html`
`python3 -B test_material_report.py -v`

No actual browser/mobile accessibility, print, Office, installed Pocket, order/purchase or deployment claim.
