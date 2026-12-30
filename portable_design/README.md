# Pocket portable native design and documents

Seven fixed W82 native endpoints, recovered and tested from exact supplied source: palette (SVG and PNG), schedule (SVG with optional PNG), Word report, paginated PDF report, XLSX single/multi-sheet workbook, editable XLSX chart, and Word table with repeat header. Input is literal structured data only. No caller-selected files, network, plugin activation or arbitrary dispatch. The existing PPTX creation route is not counted again.

Use a trusted host with Python 3.10+ and its reviewed local dependencies. The test host already supplied python-docx 1.2.0, XlsxWriter 3.3.5, openpyxl 3.1.5, ReportLab 4.4.10, Inkscape, and pdftotext. Nothing was installed or bundled; dependency availability is a host requirement, not proof of universal ChatGPT availability.

- List: `python3 -I -B portable_design/native_design.py list`
- MCP: `python3 -I -B portable_design/native_design.py mcp`
- Call: `printf '%s' '{"days":1,"tasks":[{"label":"Review","start":1,"duration":1}]}' | python3 -I -B portable_design/native_design.py call pocket_native_schedule`
- Verify: `python3 -I -B portable_design/verify_design.py`
- Verify source integrity: `cd portable_design && sha256sum -c SHA256SUMS`

Returns bounded local file data, hashes, sizes and applicable summary metadata. Revalidate on a new host. The existing ULTRA, chart, and exchange MCP endpoints remain separate; do not add these results to the larger catalog without checking for equivalence.
