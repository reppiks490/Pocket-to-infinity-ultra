# Pocket Lattice L16: JSONL quarantine receipt

Stand-alone Python 3.10+ standard-library utility; no external files, registry access, network, dependency installation, or interpretation of data as code.

```sh
python3 quarantine.py < example.jsonl
python3 -m unittest discover -v
sha256sum -c SHA256SUMS
```

Programmatic API: `quarantine(raw: bytes) -> dict` in `quarantine.py`; from the repository root import `portable_lattice.l16.quarantine`. The receipt contains `input_sha256`, `counts` with `lines`, `accepted`, `rejected`, and corresponding arrays. Every row has a 1-based physical `line` and lowercase hex `sha256`. Accepted entries carry a flat JSON `record`; rejected entries carry only a stable `reason`, never original rejected text or parser diagnostics. Passed strings remain untrusted data; this tool is not a content redactor.

LF is the sole physical separator; CR immediately before LF is part of the CRLF separator. The exact separator, when present, is included in the per-line SHA-256, and the whole-input digest includes every byte. EOF without a separator still completes a nonempty last line. Empty input has no lines; terminal LF creates no phantom line; adjacent LF separators represent actual blank lines. Spaces, tabs, and CR are whitespace; a lone CR is never a line separator. A UTF-8 BOM is not stripped and is rejected as invalid JSON.

Limits: 2 MiB input, 10,000 physical lines, 64 KiB per line including separator, 32 KiB payload including whitespace, 128 fields, nesting scan capped at 64, and 512 characters in numeric tokens (integer sign excluded). Strict JSON and UTF-8 are required. Duplicate decoded names, nonfinite literals or float overflow, lone Unicode surrogates, non-objects, and nested values are rejected. Empty objects, null fields, booleans, bounded integers, finite binary64 numbers, and strings are accepted. Number spelling is not normalized losslessly; the exact byte hashes retain identity. Large input or excess lines refuses the whole run without emitting an incomplete digest. The API raises ValueError with a stable code on either cap; the CLI emits JSON `{"error":"..."}` and exits 2. A completed mixed receipt exits 0: inspect `counts.rejected` rather than just the exit status.

The fixture is synthetic and has LF, CRLF, a duplicate, an empty line, invalid UTF-8, and an unterminated valid record. The fixture is binary because it deliberately contains invalid UTF-8. The ZIP can be unpacked anywhere; validate its checksums and rerun the real CLI from that new extraction. No hosted validation or deployment is claimed.

