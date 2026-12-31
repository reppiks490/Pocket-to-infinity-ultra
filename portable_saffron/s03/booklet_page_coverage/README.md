# Logical booklet page coverage worksheet

Compose the reviewed original left-bound logical booklet sheet plan with explicit caller-supplied page-text inventory. Page records use page number, exact text or null, and exact SHA-256 or null for null. Distinguish absent original page record, explicitly null text, empty, whitespace, textual content and logical padded blank. Each original page and each logical sheet slot gets state and supplied text hash/length; no page text is repeated. Exact supplied and non-null fractions use original page denominator; padding is excluded. Verified source bytes are not proof of physical page, edition or printer readiness.

Python 3.12 standard library. Run `python3 booklet_coverage.py < example.json`; `python3 -m unittest test_booklet_coverage.py`. Up to256 pages and8192 codepoints per text record, no printer/PDF reorder or physical fit. Existing exact v17 booklet source copied. Synthetic worked example and isolated tests only.
