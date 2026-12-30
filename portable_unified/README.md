# Pocket ULTRA: one local MCP endpoint

The unified local process exposes 385 reviewed operations across the existing exchange, chart, document, design, raster, PCM, calculus, synthesis, research, workflow image, typed transform, diagram and utility packs. It adds 40 original Signal Lab operations, one composed recording-to-HTML workflow and 118 Maker operations. The old 226 remain in place. No route count includes aliases or repeated tests. The existing package includes 90 reviewed W82 routes and 76 preexisting ULTRA methods. All tools run locally.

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

The gateway verifies 244 pinned repository files and the 385-descriptor manifest
on startup, dispatches an exact known name to one of twenty fixed reviewed local
programs, and rejects unknown routes, extra routing fields, duplicate JSON keys,
nonfinite values, oversized requests and invalid operation arguments. Each call
runs with its own temporary directory, no shell, and a 45-second timeout.
Dependencies must already be present: document generation uses python-docx,
XlsxWriter, openpyxl and ReportLab; raster rendering uses Inkscape and Pillow; PCM comparison uses installed FFmpeg.
Verification additionally uses pdftotext. Availability is checked by real
execution, not inferred from a discoverable descriptor.


Signal Lab publishes its exact 40 schemas on this endpoint. It comprises 39
numerical operations and one composed recording report. verify_signal.py
runs all 40 examples through unified MCP and compares every output with the
fixed Signal adapter. It also checks each extra-field refusal. The shared
516,096-byte stdio frame limit applies to all routes. Standalone CSV inputs
permit larger values, but requests must fit this shared MCP frame. Oversized
requests fail closed. Signal execution uses reviewed local code and the existing
Node runtime, without package installation or provider access.

Maker adds CAD geometry, panel planning, mesh checks, data exchange, lettering and engineering references. Run `python3 -I -B portable_unified/verify_maker.py` for a direct vs MCP comparison, field refusals, runtime availability checks and a gear model export and reimport. Use the standalone Maker CLI for larger inputs. This gateway allows 500,000 bytes of Maker arguments within its shared frame limit. [Maker handoff](../maker/HANDOFF.md).

The regression harness runs the four original exact suites and the PCM, numerical, research, artwork, operations, table, text, configuration, planning, HTML, measurement and PNG transform suites and then reruns their
same operation/artifact fixtures through the unified endpoint. Only transport
assertions are adapted (single server identity, filtered discovery, common error
envelope, and larger outer request limit). It compares suite result counts and
checks the unified transport separately. No user files, downloads, or external
actions are exercised.
