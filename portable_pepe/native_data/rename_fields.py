"""Simultaneous reversible literal scalar record field rename."""
import json,math
def label(s):
    if type(s) is not str or not s or len(s.encode("utf-8","strict"))>256:raise ValueError("invalid field label")
    return s
def scalar(v):
    if v is None or type(v) is bool:return
    if type(v) is int and abs(v)<=2**53-1:return
    if type(v) is float and math.isfinite(v):return
    if type(v) is str and len(v.encode("utf-8","strict"))<=4096:return
    raise ValueError("invalid scalar")
def rename(a):
    if type(a) is not dict or set(a)!={"rows","mapping"}:raise ValueError("invalid envelope")
    rows,mapping=a["rows"],a["mapping"]
    if type(rows) is not list or len(rows)>1000 or type(mapping) is not list or not 1<=len(mapping)<=128:raise ValueError("row limit")
    m={};targets=set()
    for pair in mapping:
        if type(pair) is not list or len(pair)!=2:raise ValueError("invalid mapping")
        k,v=map(label,pair)
        if k in m or v in targets:raise ValueError("noninjective mapping")
        m[k]=v;targets.add(v)
    seen=set()
    for row in rows:
        if type(row) is not dict or len(row)>128:raise ValueError("invalid row")
        for k,v in row.items():label(k);scalar(v);seen.add(k)
    if targets.intersection(seen.difference(m)):raise ValueError("target collides with unmapped field")
    out={"rows":[{m.get(k,k):v for k,v in row.items()} for row in rows],"inverse":[[v,k] for k,v in m.items()],"renamed_cells":sum(k in m and m[k]!=k for row in rows for k in row)}
    if len(json.dumps(out,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError("output limit")
    return out
