"""Reversible positional table column reordering; scalar JSON values only."""
import json
import math
import sys

def reorder(data):
    if type(data) is not dict or set(data)!={"rows","order"}:
        raise ValueError("Expected rows and column permutation")
    rows,order=data["rows"],data["order"]
    if type(order) is not list or not 1<=len(order)<=64 or any(type(x) is not int for x in order) or sorted(order)!=list(range(len(order))):
        raise ValueError("Invalid permutation")
    if type(rows) is not list or len(rows)>256:
        raise ValueError("Invalid rows")
    for row in rows:
        if type(row) is not list or len(row)!=len(order):
            raise ValueError("Invalid width")
        for val in row:
            if val is None or type(val) is bool:continue
            if type(val) is int and abs(val)<=2**53-1:continue
            if type(val) is float and math.isfinite(val):continue
            if type(val) is str and len(val.encode("utf-8","strict"))<=4096:continue
            raise ValueError("Unsupported value")
    inverse=[order.index(i) for i in range(len(order))]
    return {"rows":[[row[i] for i in order] for row in rows],"inverse_order":inverse}

def unique(pairs):
    out={}
    for key,val in pairs:
        if key in out:raise ValueError("Duplicate key")
        out[key]=val
    return out

def reject(_):raise ValueError("Nonfinite number")

def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError("Input limit")
        out=reorder(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=reject))
        print(json.dumps(out,ensure_ascii=True,allow_nan=False,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
