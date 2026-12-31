"""Bounded offline arXiv identifier parser; no network operations."""
import json
import re
import sys

MAX_BYTES = 1048576
MAX_ROWS = 1000
MAX_CHARS = 200
MODERN = re.compile(r"([0-9]{2})([0-9]{2})\.([0-9]{4,5})(?:v([1-9][0-9]*))?", re.ASCII)
LEGACY = re.compile(r"([a-z]+(?:-[a-z]+)*)(?:\.([A-Z]{2}))?/([0-9]{2})([0-9]{2})([0-9]{3})(?:v([1-9][0-9]*))?", re.ASCII)

def invalid(code):
    return {"valid": False, "reason": code}

def parse(value):
    if not isinstance(value, str):
        return invalid("type")
    if len(value) > MAX_CHARS:
        return invalid("length")
    s = value.strip(" ")
    if s.startswith("arXiv:"):
        s = s[6:]
    elif s.startswith("https://arxiv.org/abs/"):
        s = s[len("https://arxiv.org/abs/"):]
    elif s.startswith("https://arxiv.org/pdf/"):
        s = s[len("https://arxiv.org/pdf/"):]
        if s.endswith(".pdf"):
            s = s[:-4]
    m = MODERN.fullmatch(s)
    archive = subject = None
    if m:
        yy, mo, sequence, version = m.groups()
        year = 2000 + int(yy)
        if not (200704 <= year*100 + int(mo) <= 209912):
            return invalid("date")
        if len(sequence) != (4 if year < 2015 else 5):
            return invalid("sequence_width")
        identifier = yy + mo + "." + sequence
        scheme = "modern"
    else:
        m = LEGACY.fullmatch(s)
        if not m:
            return invalid("format")
        archive, subject, yy, mo, sequence, version = m.groups()
        year = (1900 if int(yy) >= 91 else 2000) + int(yy)
        if not (199107 <= year*100 + int(mo) <= 200703):
            return invalid("date")
        identifier = archive + "/" + yy + mo + sequence
        scheme = "legacy"
    if not 1 <= int(mo) <= 12:
        return invalid("date")
    if int(sequence) == 0:
        return invalid("sequence_zero")
    return {"valid": True, "reason": "ok", "scheme":scheme,
            "identifier":identifier, "canonical":"arXiv:"+identifier+("v"+version if version else ""),
            "year":year,"month":int(mo),"sequence":int(sequence),
            "version":int(version) if version else None, "legacy_archive":archive,
            "legacy_subject_hint":subject}

def main():
    def emit(obj, status=0):
        print(json.dumps(obj, ensure_ascii=True, separators=(",",":")))
        return status
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        return emit({"error":"input_limit"},2)
    try:
        def reject(_):
            raise ValueError("nonfinite")
        value=json.loads(raw.decode("utf-8"), parse_constant=reject)
        if isinstance(value,list):
            if len(value)>MAX_ROWS:
                return emit({"error":"input_limit"},2)
            if not value:
                return emit({"error":"invalid_request"},2)
            return emit([parse(row) for row in value])
        return emit(parse(value))
    except (ValueError,UnicodeError,RecursionError):
        return emit({"error":"invalid_request"},2)
if __name__=="__main__":
    sys.exit(main())
