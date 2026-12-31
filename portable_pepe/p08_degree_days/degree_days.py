"""Exact daily min/max midpoint degree-day aggregation, supplied observations only."""
import datetime,json,re,sys
def temp(x):
    if type(x) is not int or not -100000<=x<=100000:raise ValueError()
    return x
def compare(a):
    if type(a) is not dict or set(a)!={"base_millicelsius","days"}:raise ValueError()
    base=temp(a["base_millicelsius"]);days=a["days"]
    if type(days) is not list or not 1<=len(days)<=366:raise ValueError()
    last=None;h=c=0;out=[]
    for r in days:
        if type(r) is not dict or set(r)!={"date","min_millicelsius","max_millicelsius"}:raise ValueError()
        d=r["date"]
        if type(d) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",d):raise ValueError()
        when=datetime.date.fromisoformat(d)
        if last is not None and when<=last:raise ValueError()
        last=when
        lo,hi=temp(r["min_millicelsius"]),temp(r["max_millicelsius"])
        if lo>hi:raise ValueError()
        delta=lo+hi-2*base
        heat,cool=max(0,-delta),max(0,delta)
        h+=heat;c+=cool
        out.append({"date":d,"heating_numerator":heat,"cooling_numerator":cool})
    return {"days":out,"observed_days":len(out),"heating_numerator":h,"cooling_numerator":c,"denominator":2000,"unit":"Celsius degree-days","method":"daily min/max midpoint; supplied dates only"}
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
        print(json.dumps(compare(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
