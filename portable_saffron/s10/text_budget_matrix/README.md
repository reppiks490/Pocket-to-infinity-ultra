# Saffron Text Budget Matrix

**Purpose:** preflight original or authorized plain text against the different length units used by Pocket's reviewed v9 sparse records, literal paste and logical title paths. This is an independent local companion, not a new registry route or proof that a complete input is admitted by those tools.

## Run

Requires Python 3.12 (standard library only; no installs or network). From this directory:

```sh
python3 text_budget_matrix.py < example-input.json
python3 -m unittest -v test_text_budget_matrix.py
```

The input is JSON with `texts` (1–32 objects, each with a unique simple ASCII `id` and a string `text` no longer than 8192 codepoints). Stdin is capped at 262144 bytes. Output contains exact codepoint, UTF-8 byte and UTF-16 code-unit counts, SHA-256 of the original UTF-8 bytes, NFC/NFD status and comparison digests, plus per-profile size, limit, remaining, excess, shortfall, and `fits_length`. Invalid input returns exit 2 and no stdout. The original strings are never normalized, rewritten or emitted by the companion.

The sample compares decomposed e + accent with a smile emoji. The decomposed accent has 2 codepoints, 3 UTF-8 bytes and 2 UTF-16 units; the emoji has 1 codepoint, 4 bytes and 2 UTF-16 units.

## Source contract and limitations

Exact product source pin: `64cee0bbf864a68bc83098841e2e5c7b6b606d55`.

- `sparse_records.py`: blob `e0eb9b7023a578ebde2cf0be43fa34db8a1c3137`; label 1–128 codepoints, value 0–1024 codepoints.
- `literal_paste_preview.py`: blob `469e49b9825f58f1d2267c0d73be63fdd5e5f0f9`; string 0–4096 UTF-8 bytes.
- `logical_pages_html.py`: blob `5b1f8b3817fd0a5c99f7958873a687a549b70455`; title length 1–240 codepoints.

Length agreement does not establish acceptance by the complete target: e.g. whitespace-only titles, prohibited control characters, input shape, byte/record envelope limits or stale expected values are not tested by the length preflight. This companion does not validate grapheme clusters, render UI, call tools, process real spreadsheets or make external calls. Unicode normalization facts are from the installed Python Unicode database version emitted in each receipt. Only synthetic examples were tested. No native host or site integration claimed.

## Evidence

The first test-first run failed because the entry point did not exist; the scoped CLI test suite then passed. Exact example input/output and code files are included. Future integration should independently review compatibility and avoid duplicating P16's existing Unicode offset conversion.
