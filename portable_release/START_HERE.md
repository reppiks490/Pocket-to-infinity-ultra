# Pocket ULTRA portable local source snapshot

This package contains the exact 207 verified local operation descriptors and
their reviewed source, tests, and frozen synthetic task examples from ULTRA
commit fad134393856f44571de5fa01996711728c0877e. It excludes the large archive,
private transfer links, repository history, credentials, other agents' work
areas, hosted connectors, and runtime binaries. This is **not** the 1,000-route
web app or the full historical catalog.

A supported authorized local stdio MCP host can use the included endpoint:

    python -I -B portable_unified/unified.py list
    python -I -B portable_unified/unified.py mcp

Configure a host that already supports local stdio using its normal connector
settings, the actual local Python executable, and the arguments
`-I -B /absolute/path/to/portable_unified/unified.py mcp`.
The example path is a placeholder; use the extracted directory. There is no
self-installation or automatic entitlement to host tools. An ordinary free
ChatGPT chat cannot be assumed to support this local process.

Reference-compatible environment used for actual tests:
- Python 3.12.16, Node 24.24.0.
- Already installed python-docx 1.2.0, XlsxWriter 3.3.5, openpyxl 3.1.5,
  ReportLab 4.4.10, Pillow 13.0.0, lxml 6.1.1.
- Inkscape 1.4, FFmpeg 7.1.6, pdftotext 25.03.0.
- Installed timezone database (observed 2026c).
These are prerequisites, not bundled packages. If a dependency is absent,
the relevant tool refuses; it is not downloaded, installed or substituted.

To verify the reference test environment through the same fixed endpoint:

    python -I -B portable_unified/verify_unified.py
    python -I -B portable_tasks/verify_tasks.py | python -I -B portable_tasks/compare_receipts.py

The original frozen artifact examples can be materialized using the existing
reviewed fixed tool in portable_tasks. No provider calls, computer controls,
live trading, private archive restoration, external execution or autonomous
dispatch are enabled by this package.

PACKAGE_MANIFEST.json pins every original reviewed member plus this guide.
Integrity establishes byte identity with the reviewed snapshot, not a signature,
host authorization, universal OS compatibility or permission to execute unknown code.
