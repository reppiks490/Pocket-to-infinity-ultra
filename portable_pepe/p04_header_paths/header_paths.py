"""Literal bounded header mapping and restoration. No workbook or formula execution."""
import re

def _fail():
    raise ValueError("Invalid bounded header evidence")

def header_paths(args):
    if type(args) is not dict or set(args)!={"headers","policy"}:
        _fail()
    rows,policy=args["headers"],args["policy"]
    if type(policy) is not str or policy not in ("literal","carry_horizontal_missing") or type(rows) is not list or not 1<=len(rows)<=4 or type(rows[0]) is not list:
        _fail()
    width=len(rows[0])
    if not 1<=width<=64 or any(type(r) is not list or len(r)!=width for r in rows):
        _fail()
    size=0
    for row in rows:
        for v in row:
            if v is None:continue
            if type(v) is not str or len(v)>128 or re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]",v):
                _fail()
            size+=len(v)
    if size>8192:_fail()
    effective=[]
    for row in rows:
        last=None;out=[]
        for v in row:
            if v is not None:last=v
            out.append(last if v is None and policy=="carry_horizontal_missing" else v)
        effective.append(out)
    return {"policy":policy,"header_rows":len(rows),"column_count":width,"columns":[{"id":f"col_{i+1:03}","raw":[r[i] for r in rows],"effective":[r[i] for r in effective]} for i in range(width)]}

def restore_headers(args):
    if type(args) is not dict or set(args)!={"policy","header_rows","column_count","columns"}:
        _fail()
    n,m,cols=args["header_rows"],args["column_count"],args["columns"]
    if type(n) is not int or type(m) is not int or not 1<=n<=4 or not 1<=m<=64 or type(cols) is not list or len(cols)!=m:
        _fail()
    for i,c in enumerate(cols):
        if type(c) is not dict or set(c)!={"id","raw","effective"} or c["id"]!=f"col_{i+1:03}" or type(c["raw"]) is not list or len(c["raw"])!=n or type(c["effective"]) is not list or len(c["effective"])!=n:
            _fail()
    rows=[[c["raw"][j] for c in cols] for j in range(n)]
    canonical=header_paths({"headers":rows,"policy":args["policy"]})
    if any(c["effective"]!=a["effective"] for c,a in zip(cols,canonical["columns"])):
        _fail()
    return {"headers":rows,"policy":args["policy"]}
