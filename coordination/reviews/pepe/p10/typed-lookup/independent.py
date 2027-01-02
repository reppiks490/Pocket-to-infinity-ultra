import random,json
from typed_lookup import evaluate
rng=random.Random(1588)
pool=[None,False,True,0,1,-1,9007199254740991,"1","雪","e\u0301","é",""]
def status(row,keys,policy):
 if not all(k in row for k in keys): return "missing_key"
 if policy=="never" and any(row[k] is None for k in keys):return "null_key"
 return "eligible"
def compare(l,r,lk,rk,policy):
 return status(l,lk,policy)==status(r,rk,policy)=="eligible" and all(type(l[a]) is type(r[b]) and l[a]==r[b] for a,b in zip(lk,rk))
def run(l,r,policy):
 lk=["a","b"];rk=["x","y"];p=["v","z"];a=dict(left=l,right=r,left_keys=lk,right_keys=rk,right_fields=p,null_policy=policy)
 z=evaluate(a);used=set();counts={k:0 for k in ("matched","missing_key","null_key","unmatched","ambiguous")}
 assert z["right_excluded"]==[dict(row=i,status=status(q,rk,policy)) for i,q in enumerate(r) if status(q,rk,policy)!="eligible"]
 for i,q in enumerate(l):
  s=status(q,lk,policy);m=[j for j,t in enumerate(r) if compare(q,t,lk,rk,policy)]
  if s=="eligible":s="matched" if len(m)==1 else "ambiguous" if m else "unmatched"
  j=m[0] if s=="matched" else None
  if j is not None:used.add(j)
  counts[s]+=1
  assert z["rows"][i]==dict(left_index=i,left=q,status=s,match_count=len(m),right_index=j,right_projection={f:r[j][f] for f in p if f in r[j]} if j is not None else None,missing_projection=[f for f in p if f not in r[j]] if j is not None else None)
 assert z["counts"]==counts and z["unjoined_right_indices"]==[i for i in range(len(r)) if i not in used]
 return len(l)
cases=0;rows=0
for i in range(320):
 l=[{k:rng.choice(pool) for k in ("a","b","v") if rng.randrange(6)} for j in range(rng.randrange(45))]
 r=[{k:rng.choice(pool) for k in ("x","y","v","z") if rng.randrange(6)} for j in range(rng.randrange(45))]
 for policy in ("literal","never"):rows+=run(l,r,policy);cases+=1
for policy in ("literal","never"):rows+=run([dict(a=i,b=i%3) for i in range(256)],[dict(x=i,y=i%3,v=i) for i in range(256)],policy);cases+=1
a=dict(left=[],right=[],left_keys=["a"],right_keys=["x"],right_fields=["v"],null_policy="literal")
bad=[dict(a,left=[{"a":"x"*257}]),dict(a,left=[{"a":"\ud800"}]),dict(a,right=[{}]*257),dict(a,left=[{"a":[]}]),dict(a,left=[{"a":1.0}]),dict(a,right_fields=[""]),dict(a,right_keys=["x","x"]),dict(a,left=[{str(i):0 for i in range(33)}])]
for b in bad:
 try:evaluate(b)
 except ValueError:pass
 else:raise AssertionError("accepted invalid")
print(json.dumps(dict(cases=cases,rows=rows,refusals=len(bad),scope="composite typed literal lookup independent brute force")))
