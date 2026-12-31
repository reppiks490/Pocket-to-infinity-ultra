"""Compare supplied milestone dates against an explicit work calendar."""
import csv
import datetime as dt
import io
import re

def date(s):
    if type(s) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s,flags=re.ASCII):
        raise ValueError("expected YYYY-MM-DD")
    return dt.date.fromisoformat(s)

def evaluate(args):
    if type(args) is not dict or set(args)!={"start","end","weekdays","holidays","milestones"}:
        raise ValueError("invalid worksheet")
    lo,hi=date(args["start"]),date(args["end"])
    span=(hi-lo).days
    if not 0<=span<=3660: raise ValueError("calendar span exceeds limit")
    week=args["weekdays"]
    if type(week) is not list or not 1<=len(week)<=7 or any(type(i) is not int or not 1<=i<=7 for i in week) or len(set(week))!=len(week):
        raise ValueError("invalid unique weekdays")
    hol=args["holidays"]
    if type(hol) is not list or len(hol)>3661: raise ValueError("invalid holidays")
    dates=list(map(date,hol))
    if len(set(dates))!=len(dates) or any(not lo<=d<=hi for d in dates): raise ValueError("duplicate or outside holiday")
    holidays=set(dates); weekdays=set(week)
    cumulative=[]; total=0
    for i in range(span+1):
        d=lo+dt.timedelta(days=i)
        total+=int(d.isoweekday() in weekdays and d not in holidays)
        cumulative.append(total)
    m=args["milestones"]
    if type(m) is not list or not 1<=len(m)<=512: raise ValueError("invalid milestones")
    rows=[]; seen=set()
    for item in m:
        if type(item) is not dict or set(item)!={"id","baseline","revised"}: raise ValueError("invalid milestone")
        ident=item["id"]
        if type(ident) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",ident) or ident in seen: raise ValueError("invalid or repeated ID")
        seen.add(ident)
        a,b=date(item["baseline"]),date(item["revised"])
        if not lo<=a<=hi or not lo<=b<=hi: raise ValueError("milestone outside declared calendar")
        i,j=(a-lo).days,(b-lo).days
        rows.append({"id":ident,"baseline":a.isoformat(),"revised":b.isoformat(),"civil_days":j-i,"workdays":cumulative[j]-cumulative[i],"baseline_workday":a.isoweekday() in weekdays and a not in holidays,"revised_workday":b.isoweekday() in weekdays and b not in holidays})
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    return {"convention":"signed count on (earlier,later]; no rounding or roll-forward","milestones":rows,"csv":buf.getvalue()}
