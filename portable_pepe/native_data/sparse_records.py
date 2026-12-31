"""Reversible, in-memory sparse scalar record representation; no I/O."""
import math

def _label(s):
    if type(s) is not str or not 1 <= len(s) <= 128:
        raise ValueError("Invalid field label")
    try:
        s.encode("utf8")
    except UnicodeError:
        raise ValueError("Invalid Unicode") from None
    return s

def _scalar(v):
    if v is None or type(v) is bool:
        return v
    if type(v) is int and abs(v) <= 2**53-1:
        return v
    if type(v) is float and math.isfinite(v) and abs(v) <= 2**53-1:
        return v
    if type(v) is str and len(v) <= 1024:
        try:
            v.encode("utf8")
        except UnicodeError:
            raise ValueError("Invalid Unicode") from None
        return v
    raise ValueError("Invalid scalar")

def _columns(c):
    if type(c) is not list or not 1 <= len(c) <= 64:
        raise ValueError("Invalid columns")
    c = [_label(k) for k in c]
    if len(set(c)) != len(c):
        raise ValueError("Duplicate field")
    return c

def _rows(rows, cols):
    if type(rows) is not list or len(rows) > 256 or len(rows)*len(cols) > 8192:
        raise ValueError("Invalid rows or size")

def encode(a):
    if type(a) is not dict or set(a) != {"columns","rows"}:
        raise ValueError("Invalid input")
    cols = _columns(a["columns"])
    rows = a["rows"]
    _rows(rows,cols)
    allowed = set(cols)
    result = []
    for r in rows:
        if type(r) is not dict or not set(r) <= allowed:
            raise ValueError("Unexpected field")
        mask = "".join("1" if c in r else "0" for c in cols)
        result.append({"present":mask,"values":[_scalar(r[c]) for c in cols if c in r]})
    return {"columns":cols,"records":result}

def decode(a):
    if type(a) is not dict or set(a) != {"columns","records"}:
        raise ValueError("Invalid packed input")
    cols = _columns(a["columns"])
    records = a["records"]
    _rows(records,cols)
    rows = []
    for r in records:
        if type(r) is not dict or set(r) != {"present","values"}:
            raise ValueError("Invalid packed row")
        mask, vals = r["present"],r["values"]
        if type(mask) is not str or len(mask) != len(cols) or any(c not in "01" for c in mask):
            raise ValueError("Invalid presence mask")
        if type(vals) is not list or len(vals) != mask.count("1"):
            raise ValueError("Invalid compact value count")
        it = iter(_scalar(v) for v in vals)
        rows.append({c:next(it) for c,b in zip(cols,mask) if b == "1"})
    return {"columns":cols,"rows":rows}
