# AQ03 V3-A — independent complete CSV part custody

This is a bounded, offline verifier for explicitly declared independently readable synthetic CSV parts, not arbitrary raw-byte seam reconstruction. It uses the unchanged reviewed AQ03 scanner at `9f03f870f02a94baad9d2fe17551c56dd4c88e84` (SHA-256 `2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14`) in the fixed adjacent file `pinned_csvqa.py`. The scanner bytes are checked before execution.

## Run

```sh
python3 -I -B split_custody.py < example.stream
python3 -I -B test_split_custody.py -v
python3 -I -B benchmark.py --rows 1000000
```

The example is a wholly synthetic fixed two-part stream. The benchmark regenerates its own synthetic four-part stream. No files open except the fixed adjacent scanner; input is stdin only. No code activation or arbitrary command dispatch, no provider calls, no private inputs, no install. Python 3.12.16 on Linux verified; the verifier is standard library only. Benchmark's `resource` module is intended for Linux/Unix and not claimed tested on Windows.

## Wire contract

First UTF-8 JSON line is the declared manifest (`schema="AQ03-V3-parts-1"`):
- `header`: exact nonempty unique ordered CSV column labels; `numeric`: exact unique ordered subset.
- `chunk_rows`: integer 1..1,000,000 (not bool).
- `parts`: 1..128 ordered entries; each exactly `{"ordinal":1,"bytes":N,"sha256":"64 lowercase hex"}`, ordinal sequence 1..N. Part bytes 1..32 MiB, total <=256 MiB. Manifest line <=64 KiB, frame line <=256 bytes. No duplicate JSON member names or non-finite JSON constants.
- Per declared part the next UTF-8 JSON line is exactly `{"ordinal":1,"bytes":N}`, then exactly N raw CSV bytes (no extra delimiter; next frame begins immediately after N bytes). Each part must contain its own header; header-only parts are permitted. Equal bytes at different declared ordinals can legitimately occur; no content deduplication.
- After the final part the stream must finish at EOF. Refuse out-of-order/duplicated/unexpected ordinals, missing frame, frame-length mismatch, truncation, trailing bytes, invalid raw hash/header or logical incompletion. No attempt to infer a newly missing frame or resume/re-order. On first refusal withhold joined totals. Earlier accepted part receipts retain only their explicit local validity; they do not establish complete sequence. Refused part receipt (when available) is clearly `accepted:false`. Parsing is bounded by declared frame size and pinned scanner bounds, and any tail drain remains inside the frame.

Whole-input SHA-256 supplied by caller is not trusted source authentication; a maliciously replaced manifest and bytes can agree. Receipt binds exact manifest-line bytes, source pin, raw bytes per part, ordered logical chunk-receipt digest and pinned scanner summary. Logical chunk receipt aggregate is SHA-256 over canonical (ASCII JSON, sorted keys, compact) NDJSON chunk records, each including its ordinal, row count and chunk hash. Not a partition-independent merged raw digest or reconstruction; numeric policy and header are bound by manifest SHA. Complete joined totals sum rows, width mismatches, numeric cells, missing, nonfinite, invalid numeric, parse/encoding/limit anomalies, raw bytes and part count. A completed QA scan can report quality errors; completeness means integrity and parser completion, not data validity. Malformed-width rows are not numerically audited by pinned scanner. Receipt never emits original cell values. Do not publish sensitive inputs or receipts/hashes. No certainty of source identity or rights, no chart/tape reconstruction, no missing rows invented.

Tests invoke actual CLI, independent row counts and framed hash oracle, missing/reordered/duplicate/trailing, tamper, wrong header/invalid numeric selection, malformed UTF-8/CSV, lexical-equivalence versus byte-distinction, bounds and duplicate JSON. A measured synthetic million-row benchmark independently calculates all quality totals via residue-class formulas; resource measurement is scoped to that child invocation (producer memory excluded; OS max-RSS may include subprocess startup/fork), not universal throughput/space guarantee. Original AQ03 source remains unchanged in its existing PR; no integration or deploy.
