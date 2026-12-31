"""Exact declared price-grid evidence audit for bounded local synthetic OHLC CSV."""
import argparse
import csv
import io
import json
import math
import re
import sys

SCALE=10**12
MAX_BYTES=1_048_576
MAX_ROWS=10000
MAX_COLS=128
MAX_EXAMPLES=40
MAX_CELL=65536
PRICE=re.compile(r"([+-]?)([0-9]{1,18})(?:\.([0-9]{1,12}))?")
FIELDS=("open","high","low","close")

class Refusal(ValueError):
    def __init__(self,code,row=None):
        super().__init__(code)
        self.code,self.row=code,row

def parse_decimal(value,code="price",row=None):
    if not isinstance(value,str):
        raise Refusal(code,row)
    m=PRICE.fullmatch(value.strip())
    if not m:
        raise Refusal(code,row)
    sign,whole,frac=m.groups()
    n=int(whole)*SCALE+int((frac or "").ljust(12,"0"))
    return -n if sign=="-" else n

def decimal_text(n):
    sign="-" if n<0 else ""
    q,r=divmod(abs(n),SCALE)
    return sign+str(q)+("."+str(r).zfill(12).rstrip("0") if r else "")

def label(value):
    return " ".join(value.strip().lower().replace("_"," ").split())

def grid(tick,origin):
    t=parse_decimal(tick,"tick");o=parse_decimal(origin,"origin")
    if t<=0:
        raise Refusal("tick")
    return t,o

def residues(value,tick,origin):
    """Return floor index/residue, nearest index/signed residue and exact half-tie."""
    q,r=divmod(value-origin,tick)
    tie=(r*2==tick)
    nearest=q+int(r*2>tick or tie and q%2!=0)
    return q,r,nearest,value-origin-nearest*tick,tie

def new_stats():
    return {"aligned":0,"off_grid":0,"half_tick_ties":0,"positive_nearest_residual":0,"negative_nearest_residual":0,"max_abs_nearest_residual":0,
            "sum_abs_nearest_residual":0,"min_nearest_residual":None,"max_nearest_residual":None}

def summarize():
    return {"rows":0,"rows_all_aligned":0,"rows_off_grid":0,"rows_invalid_ohlc_range":0,"cells_aligned":0,"cells_off_grid":0,
            "fields":{f:new_stats() for f in FIELDS}}

def record(stats,values,params,side,row,examples):
    stats["rows"]+=1
    o,h,l,c=values
    if h<max(o,c) or l>min(o,c) or h<l:
        stats["rows_invalid_ohlc_range"]+=1
    t,origin=params
    flags=[]
    for field,value in zip(FIELDS,values):
        q,floor,nearest,signed,tie=residues(value,t,origin)
        off=bool(floor)
        flags.append(off)
        s=stats["fields"][field]
        s["off_grid" if off else "aligned"]+=1
        stats["cells_off_grid" if off else "cells_aligned"]+=1
        s["half_tick_ties"]+=int(tie)
        s["positive_nearest_residual"]+=int(signed>0)
        s["negative_nearest_residual"]+=int(signed<0)
        s["max_abs_nearest_residual"]=max(s["max_abs_nearest_residual"],abs(signed))
        s["sum_abs_nearest_residual"]+=abs(signed)
        s["min_nearest_residual"]=signed if s["min_nearest_residual"] is None else min(s["min_nearest_residual"],signed)
        s["max_nearest_residual"]=signed if s["max_nearest_residual"] is None else max(s["max_nearest_residual"],signed)
        if off and len(examples)<MAX_EXAMPLES:
            examples.append({"source":side,"row":row,"field":field,
                             "floor_index":q,"floor_residual":decimal_text(floor),"nearest_index":nearest,
                             "nearest_residual":decimal_text(signed),"half_tick_tie":tie})
    stats["rows_off_grid" if any(flags) else "rows_all_aligned"]+=1
    return flags

def finish(stats):
    for s in stats["fields"].values():
        for key in ("max_abs_nearest_residual","sum_abs_nearest_residual","min_nearest_residual","max_nearest_residual"):
            s[key]=decimal_text(s[key]) if s[key] is not None else None
    return stats

def describe_grid(params):
    return {"tick":decimal_text(params[0]),"origin":decimal_text(params[1])}

def relation(a,b):
    ta,oa=a;tb,ob=b
    b_in_a=(tb%ta==0 and (ob-oa)%ta==0)
    a_in_b=(ta%tb==0 and (oa-ob)%tb==0)
    if a_in_b and b_in_a:
        return "same"
    if a_in_b:
        return "chart_subset_of_reference"
    if b_in_a:
        return "reference_subset_of_chart"
    if (oa-ob)%math.gcd(ta,tb)==0:
        return "intersecting"
    return "disjoint"

def audit_csv(data,tick,origin,reference_tick=None,reference_origin=None):
    if not isinstance(data,bytes) or len(data)>MAX_BYTES:
        raise Refusal("input_limit")
    chart_grid=grid(tick,origin)
    if (reference_tick is None)!=(reference_origin is None):
        raise Refusal("reference_settings")
    ref_grid=grid(reference_tick,reference_origin) if reference_tick is not None else chart_grid
    try:
        text=data.decode("utf-8-sig")
    except UnicodeError:
        raise Refusal("encoding") from None
    if "\x00" in text:
        raise Refusal("csv")
    reader=csv.reader(io.StringIO(text,newline=""),strict=True)
    try:
        head=next(reader,None)
        if not head or len(head)>MAX_COLS:
            raise Refusal("headers")
        names=[label(x) for x in head]
        refs={"raw "+x for x in FIELDS};present=refs&set(names)
        if any(not n or len(n)>128 for n in names) or len(set(names))!=len(names) or not set(FIELDS)<=set(names) or present and present!=refs:
            raise Refusal("headers")
        if not present and reference_tick is not None:
            raise Refusal("reference_settings")
        ix=[names.index(f) for f in FIELDS]
        ir=[names.index("raw "+f) for f in FIELDS] if present else None
        chart=summarize()
        ref=summarize() if ir else None
        pairs={"both_aligned":0,"chart_only_off_grid":0,"reference_only_off_grid":0,"both_off_grid":0} if ir else None
        examples=[]
        for rownum,row in enumerate(reader,2):
            if chart["rows"]>=MAX_ROWS:
                raise Refusal("row_limit")
            if len(row)!=len(head):
                raise Refusal("row_width",rownum)
            if any(len(x)>MAX_CELL for x in row):
                raise Refusal("field_limit",rownum)
            c=record(chart,[parse_decimal(row[i],row=rownum) for i in ix],chart_grid,"chart",rownum,examples)
            if ir:
                r=record(ref,[parse_decimal(row[i],row=rownum) for i in ir],ref_grid,"reference",rownum,examples)
                for a,b in zip(c,r):
                    key=("both_off_grid" if b else "chart_only_off_grid") if a else ("reference_only_off_grid" if b else "both_aligned")
                    pairs[key]+=1
        if not chart["rows"]:
            raise Refusal("empty")
        total_off=chart["cells_off_grid"]+(ref["cells_off_grid"] if ref else 0)
        return {"grids":{"chart":describe_grid(chart_grid),"reference":describe_grid(ref_grid) if ref else None,
                         "relation":relation(chart_grid,ref_grid) if ref else None},"chart":finish(chart),
                "reference":finish(ref) if ref else None,"paired_alignment":pairs,"examples":examples,
                "examples_omitted":total_off-len(examples),"actual_market_price_verified":False,
                "source_grid_authenticated":False,"scope":"declared grid consistency only; synthetic averages may legitimately differ from the grid; no source or raw tape proof"}
    except csv.Error:
        raise Refusal("csv",reader.line_num) from None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tick",required=True);p.add_argument("--origin",required=True)
    p.add_argument("--reference-tick");p.add_argument("--reference-origin")
    args=p.parse_args()
    try:
        r=audit_csv(sys.stdin.buffer.read(MAX_BYTES+1),args.tick,args.origin,args.reference_tick,args.reference_origin)
        code=0
    except Refusal as e:
        r={"error":e.code}
        if e.row is not None:
            r["row"]=e.row
        code=2
    print(json.dumps(r,sort_keys=True,allow_nan=False,separators=(",",":")))
    return code

if __name__=="__main__":sys.exit(main())
