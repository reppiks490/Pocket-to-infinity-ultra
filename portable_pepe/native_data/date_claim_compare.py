"""Compare exact caller-supplied publication-date claims without inferring source truth."""
import calendar,datetime as dt,re,json
DATE=re.compile(r"([0-9]{4})(?:-([0-9]{2})(?:-([0-9]{2}))?)?")
def label(s):
    if type(s) is not str or not s.strip() or len(s.encode("utf-8","strict"))>256:raise ValueError("invalid label")
    return s
def interval(s):
    if s is None:return None
    if type(s) is not str:raise ValueError("invalid precision")
    m=DATE.fullmatch(s)
    if not m:raise ValueError("invalid date")
    y=int(m[1]);mo=int(m[2]) if m[2] else 1;d=int(m[3]) if m[3] else 1
    lo=dt.date(y,mo,d)
    hi=dt.date(y,mo,calendar.monthrange(y,mo)[1]) if m[2] else dt.date(y,12,31)
    if m[3]:hi=lo
    return lo,hi
def reconcile(a):
    if type(a) is not dict or set(a)!={"claims"} or type(a["claims"]) is not list or not 1<=len(a["claims"])<=1024:raise ValueError("invalid claims")
    groups={};seen=set()
    for r in a["claims"]:
        if type(r) is not dict or set(r)!={"identity","event","source","date"}:raise ValueError("invalid claim")
        k=(label(r["identity"]),label(r["event"]));s=label(r["source"]);p=interval(r["date"])
        if (*k,s) in seen:raise ValueError("duplicate source claim")
        seen.add((*k,s));groups.setdefault(k,[]).append((s,r["date"],p))
    out=[]
    for (identity,event),rows in sorted(groups.items()):
        values=[p for _,_,p in rows if p is not None]
        lo=max((p[0] for p in values),default=None);hi=min((p[1] for p in values),default=None)
        state="no_dated_claims" if not values else "single_dated_claim" if len(values)==1 else "disjoint" if lo>hi else "same_interval" if all(p==values[0] for p in values) else "overlap"
        overlap=[lo.isoformat(),hi.isoformat()] if values and lo<=hi else None
        out.append({"identity":identity,"event":event,"state":state,"possible_intersection":overlap,"missing_date_count":len(rows)-len(values),"claims":[{"source":s,"date":d,"interval":[p[0].isoformat(),p[1].isoformat()] if p else None} for s,d,p in sorted(rows)],"verified_publication_date":None})
    result={"groups":out,"scope":"caller-supplied literal claims only; inclusive Gregorian date intervals; no external verification"}
    if len(json.dumps(result,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError("output limit")
    return result
