"""Offline checksum and syntax validation for selected scholarly identifiers."""
import json
import re
import sys

KINDS = ("isbn10", "isbn13", "issn", "orcid")
MAX_BYTES = 1_048_576
MAX_ROWS = 1000
MAX_CHARS = 128

def result(reason, canonical=None):
    return {"valid": reason == "ok", "canonical": canonical, "reason": reason}

def mod11(body, initial_weight):
    weighted = sum(int(digit) * (initial_weight - index) for index, digit in enumerate(body))
    return (-weighted) % 11

def orcid_check(body):
    total = 0
    for digit in body:
        total = (total + int(digit)) * 2 % 11
    return (12 - total) % 11

def validate(kind, value):
    """Return validity, canonical identifier (valid only), and stable reason code."""
    if not isinstance(kind, str) or kind not in KINDS:
        return result("kind")
    if not isinstance(value, str):
        return result("type")
    if len(value) > MAX_CHARS:
        return result("length")
    # Trim ASCII spaces only. No broad Unicode digit or punctuation normalization.
    s = value.strip(" ")
    if kind in ("isbn10", "isbn13"):
        if not re.fullmatch(r"[0-9]+(?:[ -][0-9]+)*(?:[ -]?[Xx])?", s):
            return result("format")
        digits = s.replace("-", "").replace(" ", "").upper()
        pattern = r"[0-9]{9}[0-9X]" if kind == "isbn10" else r"[0-9]{13}"
        if not re.fullmatch(pattern, digits):
            return result("format")
        if kind == "isbn13":
            if digits[:3] not in ("978", "979") or digits.startswith("9790"):
                return result("prefix")
            expected = (-sum(int(d) * (1 if i % 2 == 0 else 3)
                             for i, d in enumerate(digits[:-1]))) % 10
        else:
            expected = mod11(digits[:-1], 10)
        canonical = digits
    elif kind == "issn":
        if not re.fullmatch(r"[0-9]{4}-?[0-9]{3}[0-9Xx]", s):
            return result("format")
        digits = s.replace("-", "").upper()
        expected = mod11(digits[:-1], 8)
        canonical = digits[:4] + "-" + digits[4:]
    else:
        # Recognize only the exact HTTPS host/path format or bare compact/grouped ID.
        prefix = "https://orcid.org/"
        if s.startswith(prefix):
            s = s[len(prefix):]
            if not re.fullmatch(r"[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9Xx]", s):
                return result("format")
        elif not re.fullmatch(r"(?:[0-9]{15}[0-9Xx]|[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9Xx])", s):
            return result("format")
        digits = s.replace("-", "").upper()
        expected = orcid_check(digits[:-1])
        canonical = prefix + "-".join(digits[i:i+4] for i in range(0, 16, 4))
    check = "X" if expected == 10 else str(expected)
    if digits[-1] != check:
        return result("checksum")
    return result("ok", canonical)

def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj

def reject_constant(value):
    raise ValueError("nonfinite JSON constant")

def main():
    def emit(obj, exit_code=0):
        print(json.dumps(obj, ensure_ascii=True, allow_nan=False, separators=(",", ":")))
        return exit_code
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        return emit({"error": "input_limit"}, 2)
    try:
        req = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                         parse_constant=reject_constant)
        many = isinstance(req, list)
        rows = req if many else [req]
        if len(rows) > MAX_ROWS:
            return emit({"error": "input_limit"}, 2)
        if not rows or any(not isinstance(r, dict) or set(r) != {"kind", "value"} for r in rows):
            raise ValueError("invalid envelope")
        out = [validate(r["kind"], r["value"]) for r in rows]
        return emit(out if many else out[0])
    except (ValueError, UnicodeError, RecursionError):
        return emit({"error": "invalid_request"}, 2)

if __name__ == "__main__":
    sys.exit(main())
