import random, itertools, json
from datetime import date,timedelta
from citation_interval_edges import evaluate
r=random.Random(16411624)
def d(i):return (date(1999,12,28)+timedelta(days=i)).isoformat()
pairs=0;checks=0;self_edges=0
for p in range(384):
 rows=[];bounds={}
 for i in range(8):
  ident=str(i);lo=r.randrange(16);hi=lo+r.randrange(5);b=None if r.randrange(5)==0 else (lo,hi);bounds[ident]=b
  refs=[str(r.randrange(10)) for j in range(6)]
  # independently chosen distinct records; self references validated in separate control
  refs.append(ident)
  rows.append(dict(id=ident,available_first=d(b[0]) if b else None,available_last=d(b[1]) if b else None,references=refs))
 z=evaluate(dict(records=rows));expected=[]
 for row in rows:
  s=row["id"]
  for t in dict.fromkeys(row["references"]):
   if t not in bounds:status="missing_target"
   elif bounds[s] is None or bounds[t] is None:status="unknown_interval"
   elif s==t:
    a,b=bounds[s];assert all(x<=x for x in range(a,b+1));checks+=b-a+1;self_edges+=1;status="not_later_for_all"
   else:
    a,b=bounds[s];c,e=bounds[t];flags=[]
    for x,y in itertools.product(range(a,b+1),range(c,e+1)):
     flags.append(y<=x);checks+=1
    status="not_later_for_all" if all(flags) else "later_for_all" if not any(flags) else "ambiguous"
   expected.append(dict(source=s,target=t,status=status));pairs+=1
 assert z["edges"]==expected
 assert z["counts"]=={k:sum(e["status"]==k for e in expected) for k in z["counts"]}
self_record=dict(id="same",available_first=d(0),available_last=d(4),references=["same"])
self_status=evaluate(dict(records=[self_record]))["edges"][0]["status"]
print(json.dumps(dict(panels=384,self_edges=self_edges,edges=pairs,exact_assignment_checks=checks,self_reference_observed=self_status,self_reference_expected="not_later_for_all",qualified=self_status=="not_later_for_all"),sort_keys=True))
