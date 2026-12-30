# Static HTML document and report helpers

Five first-party data-only functions using Python 3.12 standard-library HTMLParser
and literal escaping. They do not browse, retrieve links, follow resources, execute
HTML, run scripts or copy arbitrary markup into generated reports.

- html.outline: explicit heading tags, line numbers, normalized decoded text,
  and nearest prior lower-level parent. Not a rendered DOM.
- html.text_blocks: leaf paragraphs, list items, quotes and pre blocks only;
  normalizes whitespace except pre. Outer non-leaf block text is not included.
- html.extract_tables: literal rectangular explicit table rows, optional first
  all-TH row as header, caption and original cell tag/group. Invalid shapes,
  nested tables, merged cells and unsupported cell elements are refused.
- html.document_metadata: source title/lang, heading order/gap flags, explicit
  landmark counts and image alt presence. Not HTML5 validity, WCAG or visibility
  certification. Empty alt is preserved, not labeled inherently wrong.
- html.report_create: composite semantic report from literal title, sections,
  paragraphs, bullets and optional data tables. Generates fresh fixed markup
  (no script, stylesheet, links, images, forms, resources or file writes).

Parser accepts only a restricted explicit element/attribute subset, with
matched end tags, no implicit browser repair, depth/count/size bounds.
It is not a general HTML validator, sanitizer or browser. Supplied href/src
are never resolved or fetched; their values are not returned by these tools.
The source SHA-256 corresponds to the exact supplied text.

Run:

    python -I -B portable_html/native_html.py list
    python -I -B portable_html/verify_html.py
    python -I -B portable_html/verify_html.py --unified
    python -I -B portable_html/verify_html_transport.py

The integration test uses already installed lxml 6.1.1 solely to parse the
generated inert HTML, and python-docx to inspect the actual editable report.
No installation is performed.
