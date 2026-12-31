"""Exact ISO week date conversion for supplied Gregorian calendar dates."""
import datetime,json,re,sys
def convert(a):
    if type(a) is not dict:raise ValueError()
    if set(a)=={"date"}:
        s=a["date"]
        if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):raise ValueError()
        day=datetime.date.fromisoformat(s)
    elif set(a)=={"iso_year","iso_week","iso_weekday"}:
        y,w,d=a["iso_year"],a["iso_week"],a["iso_weekday"]
        if any(type(x) is not int for x in (y,w,d)):raise ValueError()
        day=datetime.date.fromisocalendar(y,w,d)
    else:raise ValueError()
    y,w,d=day.isocalendar()
    # At datetime's upper boundary a week may extend past supported Gregorian dates.
    monday=day-datetime.timedelta(days=d-1)
    try:sunday=monday+datetime.timedelta(days=6)
    except OverflowError:sunday=None
    return {"date":day.isoformat(),"iso_year":y,"iso_week":w,"iso_weekday":d,"week_start":monday.isoformat(),"week_end":sunday.isoformat() if sunday else None,"unit":"ISO Gregorian week, Monday start"}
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
        print(json.dumps(convert(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
