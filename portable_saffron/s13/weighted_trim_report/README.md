# Static weighted worksheet report

Run `python3 -B render_trim.py < example.json > result.html`; open the generated inert HTML in a browser. It calculates the result with exact pinned #479 source and prints original, median, trimmed and winsorized mean, weight totals and each retained bin; input SHA-256 is displayed. No script, live data, external requests or active spreadsheet content. Requires Python standard library, no installs.

Source pin b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558; copied from #479 exact head 02f23f7e109950669111fbde9fbd56d924f94438. The example source is supplied, not personal data. `python3 -B -m unittest -v test_report` compares 9 named metrics and all bin cells against independent extraction of producer results on example and 64 signed values, and refuses malformed input. Report output byte-identical on repeat. Static source tests only: no real browser layout, keyboard, accessibility certification or print fit demonstrated.
