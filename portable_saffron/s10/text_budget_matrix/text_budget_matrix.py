"""Data-only length budget preflight; does not execute or modify targets."""
import hashlib
import json
import re
import sys
import unicodedata

MAX_INPUT_BYTES = 262144
MAX_TEXTS = 32
MAX_CODEPOINTS = 8192
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
SOURCE_PIN = "64cee0bbf864a68bc83098841e2e5c7b6b606d55"
PROFILES = {
    "sparse_label": ("codepoints", 1, 128, "portable_pepe/native_data/sparse_records.py"),
    "sparse_value": ("codepoints", 0, 1024, "portable_pepe/native_data/sparse_records.py"),
    "literal_paste": ("utf8_bytes", 0, 4096, "portable_pepe/native_data/literal_paste_preview.py"),
    "logical_title": ("codepoints", 1, 240, "portable_pepe/native_data/logical_pages_html.py"),
}
def digest(text):
    return hashlib.sha256(text.encode("utf-8", "strict")).hexdigest()

def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON field")
        out[key] = value
    return out

def report(a):
    if type(a) is not dict or set(a) != {"texts"}:
        raise ValueError("expected texts envelope")
    texts = a["texts"]
    if type(texts) is not list or not 1 <= len(texts) <= MAX_TEXTS:
        raise ValueError("expected 1 to 32 text records")
    records = []
    seen = set()
    for row in texts:
        if type(row) is not dict or set(row) != {"id", "text"}:
            raise ValueError("expected id and text fields")
        name, value = row["id"], row["text"]
        if type(name) is not str or not ID.fullmatch(name) or name in seen:
            raise ValueError("invalid or duplicate record id")
        if type(value) is not str or len(value) > MAX_CODEPOINTS:
            raise ValueError("expected text up to 8192 codepoints")
        encoded = value.encode("utf-8", "strict")
        seen.add(name)
        counts = {
            "codepoints": len(value),
            "utf8_bytes": len(encoded),
            "utf16_units": len(value.encode("utf-16-le", "strict")) // 2,
        }
        nfc = unicodedata.normalize("NFC", value)
        nfd = unicodedata.normalize("NFD", value)
        profiles = {}
        for label, (metric, minimum, maximum, path) in PROFILES.items():
            count = counts[metric]
            profiles[label] = {
                "metric": metric, "measured": count, "min": minimum, "max": maximum,
                "fits_length": minimum <= count <= maximum,
                "remaining": max(0, maximum-count), "excess": max(0, count-maximum),
                "shortfall": max(0, minimum-count), "source_path": path,
            }
        records.append({"id": name, "counts": counts, "sha256_utf8": digest(value),
                        "normalization": {"is_nfc": value == nfc, "is_nfd": value == nfd,
                                          "nfc_sha256_utf8": digest(nfc), "nfd_sha256_utf8": digest(nfd)},
                        "profiles": profiles})
    return {"scope": "length only; other target checks and batch/transport bounds are not evaluated; text is not normalized or modified",
            "source_pin": SOURCE_PIN, "unicode_data_version": unicodedata.unidata_version, "records": records}

def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise ValueError("input byte cap exceeded")
        inp = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_object)
        out = report(inp)
    except (ValueError, UnicodeError, RecursionError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=True, sort_keys=True, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
