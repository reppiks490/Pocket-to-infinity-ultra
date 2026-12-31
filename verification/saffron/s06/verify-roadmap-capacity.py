"""Validate the modeled working dates and owner waits; no actual scheduling action."""
import hashlib,json
from datetime import date,timedelta
from pathlib import Path
PIN="bdaca2cf7c902d1601dafd4c8abea093085a4745c38ddd54c399de84bd315979"
assert hashlib.sha256(Path(__file__).with_name("roadmap_observation.py").read_bytes()).hexdigest()==PIN
from roadmap_observation import observe
def t(id,days,owner,depends=()):return dict(id=id,title=id,days=days,owner=owner,depends=list(depends))
cases=[]
p={"start":"2024-02-28","holidays":["2024-03-01"],"tasks":[t("A",4,"Alpha"),t("B",2,"ＡＬＰＨＡ"),t("C",1,"Beta",["B"])]}
r=observe(dict(plan=p,observations=[]));actual={x["id"]:(x["planned_start"],x["planned_finish"],x["model_wait_days"]) for x in r["tasks"]}
expected={"A":("2024-02-28","2024-03-05",0),"B":("2024-03-06","2024-03-07",4),"C":("2024-03-08","2024-03-08",0)}
assert actual==expected and r["modeled_workdays"]==7 and r["modeled_lower_bound_days"]==6
cases.append(dict(case="owner-label-conflict-holiday",dates=actual,modeled_workdays=7,lower_bound=6,ignore_owner_wait_disconfirmed=actual["B"][2]!=0))
p["tasks"][1]["owner"]="Gamma";r=observe(dict(plan=p,observations=[]));actual={x["id"]:(x["planned_start"],x["planned_finish"],x["model_wait_days"]) for x in r["tasks"]}
expected={"A":("2024-02-28","2024-03-05",0),"B":("2024-02-28","2024-02-29",0),"C":("2024-03-04","2024-03-04",0)}
assert actual==expected and r["modeled_workdays"]==4 and r["modeled_lower_bound_days"]==4
cases.append(dict(case="separate-labels-parallel",dates=actual,modeled_workdays=4,lower_bound=4))
p={"start":"2026-12-28","holidays":["2027-01-01"],"tasks":[t(f"T{i:02}",30,"A") for i in range(40)]}
r=observe(dict(plan=p,observations=[]));work=[];d=date(2026,12,28)
while len(work)<1200:
 if d.weekday()<5 and d.isoformat()!="2027-01-01":work.append(d.isoformat())
 d+=timedelta(days=1)
assert r["modeled_workdays"]==r["modeled_lower_bound_days"]==1200
for i,x in enumerate(r["tasks"]):
 assert (x["planned_start"],x["planned_finish"],x["model_wait_days"])==(work[30*i],work[30*i+29],30*i)
assert r==observe(dict(plan=dict(p,tasks=list(reversed(p["tasks"]))),observations=[]))
cases.append(dict(case="max-serial",tasks=40,modeled_workdays=1200,lower_bound=1200,last_finish=work[-1],last_wait=1170,reverse_exact=True))
print(json.dumps(dict(source_sha256=PIN,cases=cases,grade="actual isolated civil-date model, not elapsed or actual capacity measurement"),indent=2,sort_keys=True))
