"""Independent literal civil-date boundaries for reviewed local planning math."""
import hashlib,json
from pathlib import Path
PIN="52892678a7896403e8239cd9942dd83c19b0cabf93a78ba0c787201d5836d9d4"
assert hashlib.sha256(Path(__file__).with_name("roadmap.py").read_bytes()).hexdigest()==PIN
from roadmap import schedule
def task(i,days,deps=(),owner="Alpha"):
 return {"id":i,"title":i,"days":days,"depends":list(deps),"owner":owner}
cases=[
 ("leap","2024-02-28",["2024-03-01"],[task("A",2),task("B",2,["A"])],{"A":("2024-02-28","2024-02-29"),"B":("2024-03-04","2024-03-05")},4),
 ("non-leap-century","2100-02-26",[],[task("A",2),task("B",1,["A"])],{"A":("2100-02-26","2100-03-01"),"B":("2100-03-02","2100-03-02")},3),
 ("weekend-year","2026-12-26",["2026-12-28","2027-01-01"],[task("A",3),task("B",1,["A"])],{"A":("2026-12-29","2026-12-31"),"B":("2027-01-04","2027-01-04")},4),
 ("last-civil-date","9999-12-31",[],[task("A",1)],{"A":("9999-12-31","9999-12-31")},1),
 ("parallel-holiday","2024-02-29",["2024-03-01"],[task("A",2),task("B",2,owner="Beta"),task("C",1,["A","B"])],{"A":("2024-02-29","2024-03-04"),"B":("2024-02-29","2024-03-04"),"C":("2024-03-05","2024-03-05")},3)]
out=[]
for name,start,holidays,tasks,expected,n in cases:
 p=dict(start=start,holidays=holidays,tasks=tasks)
 r=schedule(p);got={x["id"]:(x["start"],x["finish"]) for x in r["tasks"]}
 assert got==expected and r["workdays"]==n,(name,got,expected)
 assert r==schedule(dict(p,tasks=list(reversed(tasks)),holidays=list(reversed(holidays))))
 wrong=None
 if holidays:
  w=schedule(dict(p,holidays=[]));wrong={x["id"]:(x["start"],x["finish"]) for x in w["tasks"]}
  assert wrong!=expected
 out.append(dict(case=name,expected_dates=expected,actual_dates=got,workdays=n,reverse_exact=True,ignore_holidays_disconfirmed=wrong is not None))
bad=[]
for start,holidays,tasks in [("2100-02-29",[],[task("A",1)]),("9999-12-31",[],[task("A",2)]),("9999-12-31",["9999-12-31"],[task("A",1)])]:
 try:schedule(dict(start=start,holidays=holidays,tasks=tasks))
 except ValueError:bad.append(start)
 else:raise AssertionError(start)
assert len(bad)==3
print(json.dumps(dict(source_sha256=PIN,cases=out,refusals=bad,grade="actual isolated date-only; no external calendar, scheduling action, timezone or optimization proof"),indent=2,sort_keys=True))
