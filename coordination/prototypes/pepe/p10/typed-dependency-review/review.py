import json,random,unittest,itertools
from functional_dependency import evaluate
def serial(v):return json.dumps(v,ensure_ascii=True,separators=(",",":"))
def oracle(rows,d,e):
 q=[];incomplete=[]
 for i,r in enumerate(rows):
  md=[k for k in d if k not in r];me=[k for k in e if k not in r]
  if md or me:incomplete.append(dict(row=i,missing_determinant=md,missing_dependent=me))
  else:q.append((i,serial([r[k] for k in d]),serial([r[k] for k in e])))
 groups=[]
 for _,block in itertools.groupby(sorted(q,key=lambda x:x[1]),key=lambda x:x[1]):
  block=list(block);classes=[]
  for _,g in itertools.groupby(sorted(block,key=lambda x:x[2]),key=lambda x:x[2]):
   classes.append(sorted(x[0] for x in g))
  classes.sort(key=lambda x:x[0]);member=sorted(x[0] for x in block)
  pairs=list(itertools.combinations(block,2));bad=sum(x[2]!=y[2] for x,y in pairs)
  groups.append(dict(rows=member,dependent_classes=classes,comparable_pairs=len(pairs),conflicting_pairs=bad,witness=[classes[0][0],classes[1][0]] if len(classes)>1 else None))
 groups.sort(key=lambda g:g["rows"][0])
 total=sum(g["comparable_pairs"] for g in groups);bad=sum(g["conflicting_pairs"] for g in groups)
 return dict(rows=len(rows),eligible=len(q),incomplete=incomplete,groups=groups,comparable_pairs=total,conflicting_pairs=bad,status="observed_conflict" if bad else "no_observed_conflict" if total else "no_comparable_pairs")
rng=random.Random(157110);pool=[None,False,True,0,1,-1,"0","雪","a\u0301","á","",9007199254740991,-9007199254740991]
cases=[]
for _ in range(320):
 d,e=["a","b"],["c","d"]
 rows=[{x:rng.choice(pool) for x in d+e if rng.randrange(7)} for i in range(rng.randrange(0,60))]
 cases.append((rows,d,e))
cases.extend([([{"a":"雪","b":None,"c":i%2==0,"d":i%5} for i in range(256)],["a","b"],["c","d"]),([{"a":0,"c":None}]*256,["a"],["c"]),([],["a"],["c"])])
checks=0
for rows,d,e in cases:
 z=evaluate(dict(records=rows,determinant=d,dependent=e));o=oracle(rows,d,e)
 for k,v in o.items():assert z[k]==v,(k,z[k],v);checks+=1
bad=[dict(records=[],determinant=[],dependent=["b"]),dict(records=[],determinant=["a"],dependent=["a"]),dict(records=[{"a":1.0}],determinant=["a"],dependent=["b"]),dict(records=[{"a":"\ud800"}],determinant=["a"],dependent=["b"]),dict(records=[{}]*257,determinant=["a"],dependent=["b"]),dict(records=[{"a":2**53}],determinant=["a"],dependent=["b"]),dict(records=[{"a":[]}],determinant=["a"],dependent=["b"]),dict(records=[],determinant=["a"]*2,dependent=["b"])]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(cases=len(cases),field_checks=checks,expected_refusals=len(bad),source_tests=3,local_only=True)))
