# Static anchored-tag coverage report

From supplied anchored note JSON, render a standalone HTML report showing exact note/tag counts, distinct note denominator, body state/length, source digests, and codepoint positions of all explicit anchors. Literal labels escaped; no active content. Does not display source bodies or anchor quotes, which remain in authoritative coverage JSON; the long-form CSV keeps the full matrix. No semantic inference or authenticity/independent-source assumption. No actual viewport/accessibility/physical print certification.

Python 3.12 standard library: run `python3 render_tag_coverage.py < example.json > out.html`; open example.html offline; `python3 -m unittest test_tag_report.py`. Exact #583 dependency included. Three tests independently parse the exact metadata tables for worked, max and empty cases, including literal markup and Unicode.
