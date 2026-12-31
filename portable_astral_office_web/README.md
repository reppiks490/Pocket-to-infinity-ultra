# Editable office artifact ports
Two bounded selected T216 writers, original source cee49ec3c8f50781b9c6849ca183fe63f8c6b8e4, lab_files.py blob143ccfb060b6113aca5b33e9cc5b2be93e09db0e. Exact port of title/paragraph and named section write intent with narrower limits and deterministic ZIP_STORE rather than arbitrary compression. Only three fixed internal filenames per format. No input archives, macros, external relationships, executable content or file-system writes. Actual DOCX and ODT artifacts returned as base64, byte count and SHA256; user text escaped literally. DOCX author field explicit, empty accepted; ODT headings preserve ordinary insertion order, numeric-only headings refused, LF paragraph boundaries including trailing blanks.

Run with Python 3 and already-installed python-docx for independent DOCX readback, and Node with WebCrypto support:
```sh
python verify.py /tmp/office-cases.json
node verify.mjs /tmp/office-cases.json
```
404 positive cases and 20 refusals. DOCX independently read by python-docx, ODT by ZIP and XML structure/text reconstruction. ODT not tested in a LibreOffice GUI. Node parity compares exact artifact bytes and metadata. No install, network or provider call. Native IDs existed in T216; this is web portability, not an increase in curated native count.
