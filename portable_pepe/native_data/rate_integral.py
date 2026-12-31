"""Exact trapezoid integration of supplied nonnegative mL/s samples."""
import json,sys
def integrate(a):
    if type(a) is not dict or set(a)!={"max_gap_seconds","samples"}:raise ValueError()
    limit,rows=a["max_gap_seconds"],a["samples"]
    if type(limit) is not int or not 1<=limit<=86400 or type(rows) is not list or not 2<=len(rows)<=1000:raise ValueError()
    last=None
    for r in rows:
        if type(r) is not dict or set(r)!={"second","rate_ml_s"}:raise ValueError()
        t,x=r["second"],r["rate_ml_s"]
        if type(t) is not int or not 0<=t<=31536000 or (last is not None and t<=last) or (x is not None and (type(x) is not int or not 0<=x<=10**6)):raise ValueError()
        last=t
    covered=skipped=amount=0;segments=[]
    for left,right in zip(rows,rows[1:]):
        dt=right["second"]-left["second"]
        x,y=left["rate_ml_s"],right["rate_ml_s"]
        status="included" if dt<=limit and x is not None and y is not None else "gap" if dt>limit else "missing"
        num=(x+y)*dt if status=="included" else None
        if num is None:skipped+=dt
        else:covered+=dt;amount+=num
        segments.append({"start":left["second"],"end":right["second"],"status":status,"volume_numerator":num})
    return {"volume_numerator":amount,"denominator":2,"unit":"mL","covered_seconds":covered,"excluded_seconds":skipped,"complete":skipped==0,"segments":segments,"method":"linear between supplied samples only"}
def unique(p):
    d={}
    for k,v in p:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(integrate(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
