# L16-B — exact-byte reversible JSONL quarantine custody

Fixed offline split/restore on supplied bytes using exact reviewed L16. Python 3.10+ standard library. **Inventory is sensitive raw content, not a sanitized quarantine receipt:** rejected as well as accepted bytes are retained in base64; base64 is not encryption or redaction. Use synthetic fixtures only for publication and do not upload private data. No provider access, network, code execution of input, or authenticity beyond self-consistent bytes.

From clean extracted ZIP root:
```sh
python3 -m portable_lattice.l16.custody.custody < portable_lattice/l16/custody/example.split.json
python3 -m portable_lattice.l16.custody.custody < portable_lattice/l16/custody/example.restore.json
python3 -m unittest portable_lattice.l16.custody.test_custody -v
sha256sum -c portable_lattice/l16/custody/SHA256SUMS
```

API `split(raw: bytes)->dict`, `restore(inventory: dict)->bytes` in `portable_lattice.l16.custody.custody`. Split runs pinned L16 on exact raw bytes and records whole source SHA-256, byte length, parent pins, entire quarantine receipt, and an ordered list of every physical line (accepted or rejected) with 1-based ordinal, classification, exact byte length, line SHA-256 and canonical RFC 4648 padded standard base64. LF is sole physical separator, included in the line hash and encoded payload; CRLF, blank lines, malformed/invalid UTF-8, final LF absence, and arbitrary scalar bytes preserved. Empty input has no lines. A rejected line larger than L16 line limit remains recoverable within source byte cap.

Restore rejects unknown schema fields, parent/source/line digest mismatch, wrong lengths, missing, duplicate or out-of-order ordinals, empty line segments, noncanonical base64, missing/interior LF in nonterminal physical segments, bad classifications and oversized requests. Reassemble exact bytes, verify full source SHA/length, rerun pinned L16, then compare the entire rederived receipt with type-sensitive equality (bool/int/real distinct, float signed zero retained) and compare line classification. A successful result establishes self-consistency and exact reconstruction relative to the supplied trusted source digest; malicious replacement of all bytes and all hashes is not authentication. The archive is not a truth, identity or provenance claim.

CLI exact JSON `{"operation":"split","source_base64":"..."}` returns inventory; `{"operation":"restore","inventory":{...}}` returns canonical base64, source digest and length. Strict JSON UTF-8, duplicate JSON properties, nonfinite numeric values refused. Invalid API input raises ValueError; CLI deterministic error JSON/exit 2, completed split/restore exit 0. Source cap 2 MiB, 10,000 physical lines (L16); CLI request cap 16 MiB. No raw rejected content is printed in error messages.

Synthetic fixture mixes CRLF, invalid UTF-8, blank line, duplicate key and LF-absent final line. Independent byte segmentation oracle compares regex split against returned exact bytes/digests on 106 cases, including seeded arbitrary bytes, tests oversize altered custody and actual CLI operations. Archive includes unchanged original reviewed L16 module (source hash independently verified against exact originally retained ZIP and checked before import); publish only the new `portable_lattice/l16/custody/` subtree and synthetic example.

