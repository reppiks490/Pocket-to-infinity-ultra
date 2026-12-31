# Literal EPUB3 web port

Existing first-party T216 `doc.epub_create` source: `cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4:pocket_forward/execution-bridge/lab_files.py` blob `143ccfb060b6113aca5b33e9cc5b2be93e09db0e`.

Creates a fixed-member, uncompressed book.epub from a title, optional empty author, and 1–24 chapter heading/body pairs; max 8,000 combined text characters, 128 paragraphs, 85,000 output bytes. All text is escaped, no active content, external resources, arbitrary names or input archives. CR/LF normalized; LF-delimited paragraphs. Stable identifier hashes normalized compact JSON rather than upstream Python repr. ZIP timestamp fixed; mimetype first and stored. This is a narrow portable web port, not a new native tool or a provider binding.

Execute locally from this folder, no installs:
`python verify.py /tmp/epub-cases.json && node verify.mjs /tmp/epub-cases.json`.
Independent Python standard-library ZIP, CRC, XML package, manifest, spine, navigation, and literal chapter readback; 403 positives and 19 refusals; JS exact byte parity. No reader GUI or EPUBCheck certification claimed. Actual registered Python, Worker and built browser cases separately verified.
