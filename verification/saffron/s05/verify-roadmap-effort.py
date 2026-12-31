"""Independent exact matched effort and owner-group denominator controls."""
import hashlib,json
from pathlib import Path
from fractions import Fraction
PIN="bdaca2cf7c902d1601dafd4c8abea093085a4745c38ddd54c399de84bd315979"
assert hashlib.sha256(Path(__file__).with_name("roadmap_observation.py").read_bytes()).hexdigest()==PIN
from roadmap_observation import observe
cases=[]
for name,days,reported,owners in [
 ("partial_equal",[2,3,4],[0,5,None],["A","A","B"]),
 ("no_observations",[5,7],[None,None],["A","B"]),
 ("zero_only",[3,7],[0,None],["A","B"]),
 ("complete",[3,7],[0,10],["A","B"]),
 ("max",[30]*40,[365 if i%2==0 else None for i in range(40)],["A" if i%2==0 else "B" for i in range(40)]),
 ("unequal_group",[1,2,3,4],[1,None,None,9],["A","B","B","B"])]:
 tasks=[dict(id=f"T{i:02}",title=f"Task {i}",owner=owner,days=d,depends=[]) for i,(d,owner) in enumerate(zip(days,owners))]
 obs=[dict(id=t["id"],reported_days=v) for t,v in zip(tasks,reported) if v is not None]
 r=observe({"plan":{"start":"2026-12-28","holidays":[],"tasks":tasks},"observations":obs})
 def expected(indices):
  matched=[i for i in indices if reported[i] is not None]
  a=sum(reported[i] for i in matched) if matched else None
  p=sum(days[i] for i in matched)
  return dict(tasks=len(indices),observed_tasks=len(matched),coverage_fraction=str(Fraction(len(matched),len(indices))),planned_days_all=sum(days[i] for i in indices),planned_days_matched=p,reported_days=a,variance_days=a-p if a is not None else None)
 e=expected(list(range(len(days))))
 assert all(r["summary"][k]==v for k,v in e.items())
 for group in r["owner_groups"]:
  g=expected([i for i,o in enumerate(owners) if o.lower()==group["owner_key"]]);assert all(group["summary"][k]==v for k,v in g.items())
 wrong=e["reported_days"]-e["planned_days_all"] if e["reported_days"] is not None else None
 cases.append(dict(case=name,expected=e,owner_groups=len(r["owner_groups"]),wrong_full_plan_variance=wrong,alternative_disconfirmed=wrong!=e["variance_days"]))
assert sum(x["alternative_disconfirmed"] for x in cases)==4
print(json.dumps(dict(source_sha256=PIN,cases=cases,grade="actual isolated exact supplied-model effort; no actual elapsed time or inference"),indent=2,sort_keys=True))
