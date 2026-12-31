"""Bounded offline DOI reference normalization, not registration verification."""
import json
import re
import sys
from urllib.parse import quote, unquote_to_bytes

MAX_BYTES = 1_048_576
MAX_ROWS = 1000
MAX_CHARS = 4096
FOLD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
PREFIX = re.compile(r"10\.[0-9]+(?:\.[0-9]+)*")
URL = re.compile(r"(?:(?:https?://)?(?:dx\.)?doi\.org/)(.*)", re.I | re.ASCII)
PATH = re.compile(r"[A-Za-z0-9._~!$&'()*+,=:@;/%-]+")
ESCAPE = re.compile(r"%(?![0-9A-Fa-f]{2})")

def outcome(reason, doi=None, url=None):
    return {"supported": reason == "ok", "doi": doi, "url": url, "reason": reason}

def normalize(value):
    """Return a supported syntax flag, ASCII-case-folded name, URL and reason."""
    if not isinstance(value, str):
        return outcome("type")
    if len(value) > MAX_CHARS:
        return outcome("length")
    text = value.strip(" ")
    if any(not c.isprintable() or c.isspace() and c != " " for c in text):
        return outcome("characters")
    if text[:4].translate(FOLD) == "doi:":
        text = text[4:].strip(" ")
        # A visual label and a percent-encoded doi: URI can be indistinguishable.
        # Only URL path forms are decoded here.
        if any(c in text for c in "%?#"):
            return outcome("ambiguous")
        prefix, sep, suffix = text.partition("/")
    else:
        match = URL.fullmatch(text)
        if match:
            path = match.group(1)
            if "?" in path or "#" in path:
                return outcome("ambiguous")
            if ESCAPE.search(path):
                return outcome("encoding")
            prefix, sep, encoded = path.partition("/")
            # Require literal separator and numeric prefix; don't guess encoded prefix.
            if not sep or not PREFIX.fullmatch(prefix):
                return outcome("syntax")
            if not PATH.fullmatch(path):
                return outcome("characters")
            try:
                suffix = unquote_to_bytes(encoded).decode("utf-8", "strict")
            except UnicodeError:
                return outcome("encoding")
        else:
            if re.match(r"(?:[A-Za-z][A-Za-z0-9+.-]*://|(?:dx\.)?doi\.org)", text, re.I):
                return outcome("host")
            prefix, sep, suffix = text.partition("/")
    if not sep or not PREFIX.fullmatch(prefix) or not suffix:
        return outcome("syntax")
    if any(not c.isprintable() or c.isspace() or c == "\\" for c in suffix):
        return outcome("characters")
    if any(part in (".", "..") for part in suffix.split("/")):
        return outcome("ambiguous")
    suffix = suffix.translate(FOLD)
    # Encode slash, percent, hash, question mark, semicolon and other special bytes;
    # retain documented safe punctuation, plus as plus (never form-decode).
    url = "https://doi.org/" + prefix + "/" + quote(suffix, safe="-._~!$&'()*+,=:@", encoding="utf-8", errors="strict")
    if len(url) > MAX_CHARS:
        return outcome("length")
    return outcome("ok", prefix + "/" + suffix, url)

def invalid_constant(_):
    raise ValueError("nonfinite")

def main():
    def emit(value, status=0):
        print(json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")))
        return status
    raw = sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        return emit({"error":"input_limit"},2)
    try:
        obj=json.loads(raw.decode("utf-8"),parse_constant=invalid_constant)
        if isinstance(obj,list):
            if len(obj)>MAX_ROWS:
                return emit({"error":"input_limit"},2)
            if not obj or any(isinstance(x,(list,dict)) for x in obj):
                raise ValueError("invalid envelope")
            return emit([normalize(x) for x in obj])
        if not isinstance(obj,str):
            raise ValueError("invalid envelope")
        return emit(normalize(obj))
    except (UnicodeError,ValueError,RecursionError):
        return emit({"error":"invalid_request"},2)

if __name__=="__main__":
    sys.exit(main())
