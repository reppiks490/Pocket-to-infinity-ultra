# Explicit form coverage report
Original static HTML on exact S03 form audit. Four summary metrics, exact required opportunity ratios, field and form coverage tables, and literal state evidence (100 rows × 32 fields max). Zero and false remain valid; optional/not-applicable excluded; not applicable with nonblank flagged. No inference or imputation. Fixed table headings, labeled scroll areas, plain-text status, no scripts/remote resources. Literal values are escaped JSON, not evaluated. No actual rendered accessibility, viewport or print certification.

`python3 -B render_form.py < example.json > report.html`
`python3 -B test_form_report.py -v`

Only use synthetic or authorized non-sensitive inputs. Python standard library.
