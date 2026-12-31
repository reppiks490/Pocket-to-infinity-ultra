# E07 (L02-C) — exact raw JSONL custody and typed inverse replay

Original fixed offline Python 3.10+ standard-library workflow. It first
splits and restores each supplied raw snapshot with exact reviewed L16-B
custody and L16 quarantine, then conditionally executes exact L02 multiset
comparison and L02-B inverse replay over all accepted rows. Unlike E01/E02,
both raw byte restorations and actual target multiset/inverse are
independently checked. Source ZIP vendors exact reviewed dependencies;
integrated code imports established siblings.

From source ZIP root:
```sh
python3 -B -m portable_lattice.l02.e07.custody_replay < portable_lattice/l02/e07/example.json
python3 -B -m portable_lattice.l02.e07.custody_replay < portable_lattice/l02/e07/example.strict.json
python3 -B -m unittest discover -s portable_lattice/l02/e07 -v
sha256sum -c SHA256SUMS
```

One strict UTF-8 JSON envelope up to 2 MiB exactly contains before_base64,
after_base64 (canonical standard base64, max 512 KiB decoded each), key_fields
(1–8 unique literal portable field names), and policy ("strict" or
"accepted-only"). Raw bytes may contain malformed/non-UTF8 JSONL; the custody
layer classifies physical lines including CRLF and unterminated final line.
It restores identical source bytes and validates receipts before any delta.

Strict with any rejected line refuses before L02 comparison or replay
(exit 2, fixed QUARANTINE_REJECTED JSON stderr including only counts/reason
codes/line ordinal, empty stdout). Accepted-only reports rejected counts
and reasons and labels accepted_rows_only_partial for any rejection.
Neither mode establishes source authenticity, completeness or row order
of multiset replay. Every accepted row goes to L02: missing/null key,
nonportable integer, field/row limits or other L02 rejection fails the
entire request rather than silently dropping a row. Exact original L02
scalar byte budget applies. Invalid envelope/base64/key/limits/duplicate
JSON keys refuse fixed INVALID_INPUT stderr exit 2, empty stdout.

No input records, key names, raw content/base64, residual values or inverse
rows are emitted. Receipt contains only digests, counts, flags and rejection
ordinals/reasons; input/custody/replay digests are not encryption/privacy
or authentication and may leak low entropy inputs. Handle receipts with
source sensitivity. Exact raw source/restore SHA-256 covers original bytes.
Stage SHA-256 covers compact UTF-8 sorted-key JSON (no terminal LF). Independent
typed canonical row-token Counter verifies the reconstructed target equals
the *actual accepted after* and inverse equals accepted before, distinguishing
true, integer 1, real 1.0, and string "1". Canonical multiset digest sorts
row tokens with multiplicity. No input row order is asserted by replay.
No provider, dynamic dispatch, network, input-executed code, file writes,
or completeness/privacy/real-world validation claims.

Six tests: 100 independent randomized typed-multiset roundtrip controls,
18 invalid CLI cases, strict refusal before delta/replay verified via mocks,
actual stage digest reconstruction, empty and raw CRLF/unterminated cases.
Two exact synthetic CLI fixtures: accepted-only with malformed bytes and
duplicate-key rejection plus typed duplicate residuals; strict clean data
with changed source byte ordering but identical row multiset. Original
dependencies acquired from exact remote ZIP readbacks L16-B and L02-B;
their SHA-256 and exact component hashes are pinned in MANIFEST.json.
