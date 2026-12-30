# Pocket ULTRA: one local MCP endpoint

This additive integration makes the 90 reviewed W82 exchange, chart, document,
design, raster and canonical PCM inspection operations available from a single local process. It does not
create 90 new operations: it reunites the 88 operations already merged in
PRs #13, #19, #20 and #21, and adds two reviewed W82 PCM methods. No provider calls or host permission changes.

From the repository root, using Python 3.12 and Node 22 or newer:
```sh
python -I -B portable_unified/unified.py list
python -I -B portable_unified/unified.py mcp
python -I -B portable_unified/verify_unified.py
```

An authorized MCP client that supports **local stdio** can configure its own
Python executable with arguments `-I -B /absolute/path/to/portable_unified/unified.py mcp`.
The client must grant local execution itself. This is not a hosted/free-tier
ChatGPT connector, and it cannot install itself in a chat.

The gateway verifies 62 pinned repository files and the 90-descriptor manifest
on startup, dispatches an exact known name to one of five fixed reviewed local
programs, and rejects unknown routes, extra routing fields, duplicate JSON keys,
nonfinite values, oversized requests and invalid operation arguments. Each call
runs with its own temporary directory, no shell, and a 45-second timeout.
Dependencies must already be present: document generation uses python-docx,
XlsxWriter, openpyxl and ReportLab; raster rendering uses Inkscape and Pillow; PCM comparison uses installed FFmpeg.
Verification additionally uses pdftotext. Availability is checked by real
execution, not inferred from a discoverable descriptor.

The regression harness runs the four original exact suites and the new PCM suite and then reruns their
same operation/artifact fixtures through the unified endpoint. Only transport
assertions are adapted (single server identity, filtered discovery, common error
envelope, and larger outer request limit). It compares suite result counts and
checks the unified transport separately. No user files, downloads, or external
actions are exercised.
