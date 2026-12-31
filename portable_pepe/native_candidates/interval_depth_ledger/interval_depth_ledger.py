"""Exact observed precipitation depth total for nonoverlapping supplied intervals."""
import re
from fractions import Fraction as F
def ident(s):return type(s) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",s) is not None
def total(a):
    if type(a) is not dict or set(a)!={"start_second","end_second","series","intervals"}:raise ValueError("expected one declared series and time window")
    lo,hi,series,rows=a["start_second"],a["end_second"],a["series"],a["intervals"]
    if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=31536000 or not ident(series) or type(rows) is not list or len(rows)>1024:
        raise ValueError("bounds")
    out=[];seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"id","series","start","end","unit","depth"}:raise ValueError("invalid interval")
        i,s,e,u,v=r["id"],r["start"],r["end"],r["unit"],r["depth"]
        if not ident(i) or i in seen or r["series"]!=series or type(s) is not int or type(e) is not int or not lo<=s<e<=hi or u not in ("mm","in"):
            raise ValueError("invalid interval identity, units or range")
        seen.add(i)
        if v is None:converted=None
        elif type(v) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?",v):converted=F(v)*(F(127,5) if u=="in" else 1)
        else:raise ValueError("expected bounded nonnegative decimal or null")
        out.append({**r,"depth_mm":None if converted is None else str(converted)})
    cursor=lo;observed=missing=gap=0;amount=F();zero=0
    out.sort(key=lambda x:(x["start"],x["end"],x["id"]))
    for r in out:
        s,e,v=r["start"],r["end"],r["depth_mm"]
        if s<cursor:raise ValueError("overlap would double count")
        gap+=s-cursor;cursor=e
        if v is None:missing+=e-s
        else:observed+=e-s;amount+=F(v);zero+=int(F(v)==0)
    gap+=hi-cursor
    return {"series":series,"window":[lo,hi],"observed_seconds":observed,"null_seconds":missing,"gap_seconds":gap,"known_depth_mm":None if observed==0 else str(amount),"zero_intervals":zero,"complete":observed==hi-lo,"intervals":out,"note":"Sum only supplied nonoverlapping interval accumulations. No extrapolation or weather prediction; null is not zero."}
