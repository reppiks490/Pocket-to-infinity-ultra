# Portable print artifacts
Ports selected from Astral T216 source at cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4. Two existing native IDs, not newly invented native tools. The month matrix route is distinct from this self-contained downloadable HTML calendar. PDF generation writes literal Windows-1252 characters as encoded text, no external resources, fixed font and bounded pages. The port deliberately uses a narrower, explicit wrapping contract (space-delimited words, then fixed-length splits; LF only) than the original textwrap routine. No calendar writes, browser/network actions, scripts, file retrieval, or external fonts. All input is supplied text; no automatic saving. Both return base64, bytes and SHA-256.

Run with Python 3 and already-installed pdftotext, then Node with WebCrypto support:
```sh
python verify.py /tmp/print-cases.json
node verify.mjs /tmp/print-cases.json
```
417 positive independent HTML calendar/PDF readback cases and 18 invalid inputs. PDF is checked by xref, stream lengths and actual pdftotext output. HTML table dates and notes checked through HTMLParser. Node replay compares exact bytes and metadata, not just status. No package installation required or performed.
