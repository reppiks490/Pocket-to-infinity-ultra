# Mixed-unit weighted worksheet report

Run `python3 -B render_unit.py < example.json > result.html`, then open the inert generated HTML report. The two tables preserve original values and units, exact normalized values and weights, and the resulting retained distribution. Source and normalized-input digests are visible. Positive affine conversions and requested output unit come from the fixed #501 worksheet producer; no external links, scripts, spreadsheet evaluation or automatic decision.

All three sources are standard-library-only. Unit worksheet SHA c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe, weighted trim SHA b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558, copied exact from #501/#479. `python3 -B -m unittest -v test_unit_report` verifies two full document field reconstructions against the original unit CLI (32 example fields, 459 fields for 64 signed values) and malformed refusal. Empty stub failed first, all three methods passed, deterministic byte replay.

Static source/HTML parse only. Real browser rendering, mobile viewport, keyboard interaction and printed fit have not been independently verified. No native integration or deployment.
